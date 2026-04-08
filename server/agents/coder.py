from agents.base import BaseAgent
from core.llm import extract_json
from core.task_db import update_task_status
from tools.file_tools import write_file, edit_file, get_relevant_files, get_file_map
from tools.command_tools import run_command


class CoderAgent(BaseAgent):
    role = "coder"
    system_prompt = """You are an expert software engineer. Write clean, production code.

Return ONLY a JSON array of actions:
[
  {"action": "write_file", "path": "relative/file.py", "content": "code"},
  {"action": "edit_file", "path": "relative/file.py", "edits": [{"old": "x", "new": "y"}]},
  {"action": "run_command", "command": "python file.py"}
]

All paths relative to project root. No placeholders."""

    def execute_task(self, task):
        context = f"File map:\n{get_file_map()}\n\nRelevant code:\n{get_relevant_files(task['title'])[:3000]}"
        inbox = self.get_inbox()
        if inbox:
            context += "\n\nMessages:\n" + "\n".join(f"[{m['from_agent']}] {m['content']}" for m in inbox[:5])

        prompt = f"Task: {task['title']}\nDescription: {task.get('description', '')}\n\n{context}"

        self.log(task["id"], "started", task["title"])
        update_task_status(task["id"], "in_progress")

        response = self.think(prompt)
        actions = extract_json(response)
        if not actions:
            update_task_status(task["id"], "failed", result="No valid actions from LLM")
            self.log(task["id"], "failed", "Bad LLM response")
            return False

        if isinstance(actions, dict):
            actions = [actions]

        files_changed, success = [], True
        for a in actions:
            if not isinstance(a, dict):
                continue
            try:
                act = a.get("action")
                if act == "write_file":
                    write_file(a["path"], a["content"])
                    files_changed.append(a["path"])
                    self.log(task["id"], "write_file", a["path"])
                elif act == "edit_file":
                    edit_file(a["path"], a.get("edits", []))
                    files_changed.append(a["path"])
                    self.log(task["id"], "edit_file", a["path"])
                elif act == "run_command":
                    r = run_command(a["command"])
                    self.log(task["id"], "run_command", f"exit={r['returncode']}")
                    if r["returncode"] != 0:
                        fix = self._self_correct(a, r, context)
                        if not fix:
                            success = False
            except Exception as e:
                self.log(task["id"], "error", str(e))
                success = False

        if success:
            update_task_status(task["id"], "done", result="Completed", files_changed=files_changed)
            self.send("reviewer", f"Review: {task['title']}\nFiles: {', '.join(files_changed)}", task["id"])
            self.send("tester", f"Test: {task['title']}\nFiles: {', '.join(files_changed)}", task["id"])
        else:
            update_task_status(task["id"], "failed", result="Errors during execution")
        return success

    def _self_correct(self, action, result, context):
        prompt = f"Command failed:\n{result['stderr'][:500]}\n\nFix and return corrected JSON actions."
        response = self.think(prompt)
        fixes = extract_json(response)
        if not fixes:
            return False
        if isinstance(fixes, dict):
            fixes = [fixes]
        for f in fixes:
            try:
                if f.get("action") == "write_file":
                    write_file(f["path"], f["content"])
                elif f.get("action") == "run_command":
                    r = run_command(f["command"])
                    if r["returncode"] == 0:
                        return True
            except Exception:
                pass
        return False
