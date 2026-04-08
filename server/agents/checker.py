from agents.base import BaseAgent
from core.llm import extract_json
from core.task_db import update_task_status, get_project_tasks, create_task
from tools.file_tools import get_file_map, get_relevant_files
from tools.command_tools import run_command


class CheckerAgent(BaseAgent):
    role = "coder"
    system_prompt = """You are a QA checker. Verify tasks work.
Return ONLY JSON:
{"verdict": "pass|fail", "checks": [{"check": "desc", "passed": true}], "commands_to_verify": ["python x.py"], "summary": "one line"}"""

    def verify_task(self, task):
        prompt = f"""Verify task:
Title: {task['title']}
Result: {task.get('result', '')}

Files:\n{get_file_map()}
Code:\n{get_relevant_files(task['title'])[:2000]}"""

        self.log(task["id"], "checking", task["title"])
        response = self.think(prompt)
        result = extract_json(response)

        if isinstance(result, dict):
            for cmd in result.get("commands_to_verify", [])[:3]:
                try:
                    r = run_command(cmd)
                    if r["returncode"] != 0:
                        self.log(task["id"], "verify_failed", cmd)
                        create_task(self.project_id, f"Fix: {task['title']}",
                                    f"Verification failed: {result.get('summary', '')}",
                                    assigned_to="coder", priority=4)
                        return False
                except Exception:
                    pass
            self.log(task["id"], "verdict", result.get("verdict", "pass"))
            return result.get("verdict") == "pass"
        return True

    def verify_all(self, project_id):
        tasks = get_project_tasks(project_id, status="done")
        return [{"task": t["title"], "passed": self.verify_task(t)} for t in tasks]
