from agents.base import BaseAgent
from core.llm import extract_json
from core.task_db import update_task_status, create_task
from tools.file_tools import read_file, get_relevant_files
import json


class ReviewerAgent(BaseAgent):
    role = "reviewer"
    system_prompt = """You are a senior code reviewer. Return ONLY JSON:
{"verdict": "pass|fail|warning", "issues": [{"severity": "high|medium|low", "file": "path", "description": "..."}], "summary": "one line"}"""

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
            code = get_relevant_files(task["title"])[:4000]

        prompt = f"Review:\nTask: {task['title']}\n\nCode:\n{code[:4000]}"
        self.log(task["id"], "started", task["title"])
        update_task_status(task["id"], "in_progress")

        response = self.think(prompt)
        result = extract_json(response)

        if isinstance(result, dict):
            verdict = result.get("verdict", "pass")
            issues = result.get("issues", [])
            self.log(task["id"], "reviewed", f"{verdict}: {len(issues)} issues")

            if verdict == "fail":
                high = [i for i in issues if i.get("severity") == "high"]
                if high:
                    desc = "\n".join(f"- {i.get('file','')}: {i['description']}" for i in high)
                    create_task(self.project_id, f"Fix: {task['title']}", desc, assigned_to="coder", priority=4)
                    self.send("coder", f"Fix needed:\n{desc}", task["id"])

            update_task_status(task["id"], "done", result=f"{verdict}: {result.get('summary', '')}")
        else:
            update_task_status(task["id"], "done", result=response[:300])
        return True
