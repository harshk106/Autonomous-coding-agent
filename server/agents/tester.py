from agents.base import BaseAgent
from core.llm import extract_json
from core.task_db import update_task_status, create_task
from tools.file_tools import write_file, read_file, get_relevant_files
from tools.command_tools import run_command
import json


class TesterAgent(BaseAgent):
    role = "coder"
    system_prompt = """You are a test engineer. Write pytest tests.
Return ONLY JSON array:
[{"action": "write_file", "path": "tests/test_x.py", "content": "code"}, {"action": "run_command", "command": "python -m pytest tests/ -v"}]"""

    def execute_task(self, task):
        files = []
        if task.get("files_changed"):
            try:
                files = json.loads(task["files_changed"])
            except Exception:
                pass

        code = ""
        for f in files:
            try:
                code += f"\n--- {f} ---\n{read_file(f)}\n"
            except Exception:
                pass
        if not code:
            code = get_relevant_files(task["title"])[:3000]

        prompt = f"Write tests:\nTask: {task['title']}\n\nCode:\n{code[:3000]}"
        self.log(task["id"], "started", task["title"])
        update_task_status(task["id"], "in_progress")

        response = self.think(prompt)
        actions = extract_json(response)
        if not actions:
            update_task_status(task["id"], "failed", result="No test actions")
            return False

        if isinstance(actions, dict):
            actions = [actions]

        passed = True
        for a in actions:
            try:
                if a.get("action") == "write_file":
                    write_file(a["path"], a["content"])
                    self.log(task["id"], "write_test", a["path"])
                elif a.get("action") == "run_command":
                    r = run_command(a["command"])
                    self.log(task["id"], "run_test", f"exit={r['returncode']}")
                    if r["returncode"] != 0:
                        passed = False
                        self.send("coder", f"Tests failed:\n{r['stderr'][:300]}", task["id"])
                        create_task(self.project_id, f"Fix tests: {task['title']}",
                                    f"Output:\n{r['stdout'][:300]}\n{r['stderr'][:300]}",
                                    assigned_to="coder", priority=4)
            except Exception as e:
                self.log(task["id"], "error", str(e))
                passed = False

        update_task_status(task["id"], "done" if passed else "failed",
                           result="Tests passed" if passed else "Tests failed")
        return passed
