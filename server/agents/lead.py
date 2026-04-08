from agents.base import BaseAgent
from core.llm import extract_json
from core.task_db import create_task, get_project_tasks, get_project


class LeadAgent(BaseAgent):
    role = "planner"
    system_prompt = """You are a Lead Software Engineer and Project Manager.
Break projects into concrete tasks and assign to agents.

Agent roles: architect, coder, tester, reviewer, devops

Return ONLY a JSON array:
[{"title": "...", "description": "...", "type": "code|test|review|config|design", "assigned_to": "agent_role", "priority": 1-5}]

Order by dependency. Priority 5 = highest."""

    def create_plan(self, description, architecture=""):
        prompt = f"""Break this project into tasks.

Project: {description}
Architecture: {architecture or 'Design as you see fit.'}
Existing tasks: {len(get_project_tasks(self.project_id))}"""

        response = self.think(prompt)
        self.log(None, "plan_created", response[:500])
        tasks = extract_json(response)
        if not isinstance(tasks, list):
            return []

        created = []
        for t in tasks:
            if not isinstance(t, dict) or "title" not in t:
                continue
            tid = create_task(
                self.project_id, t["title"], t.get("description", ""),
                t.get("type", "code"), t.get("assigned_to", "coder"), t.get("priority", 1))
            created.append({"id": tid, **t})
            self.send(t.get("assigned_to", "coder"), f"New task: {t['title']}", tid)
        self.log(None, "tasks_assigned", f"{len(created)} tasks created")
        return created

    def check_progress(self):
        tasks = get_project_tasks(self.project_id)
        failed = [t for t in tasks if t["status"] == "failed"]
        if not failed:
            return "ok"
        prompt = f"""Tasks failed. Create fix tasks. Return JSON array.

Failed:
{chr(10).join(f"- {t['title']}: {t.get('result', '')}" for t in failed)}"""

        response = self.think(prompt)
        fixes = extract_json(response)
        if isinstance(fixes, list):
            for t in fixes:
                if isinstance(t, dict) and "title" in t:
                    create_task(self.project_id, t["title"], t.get("description", ""),
                                assigned_to=t.get("assigned_to", "coder"), priority=4)
        return "fixes_created"
