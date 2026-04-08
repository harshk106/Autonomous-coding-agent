from core.llm import call_role, extract_json
from core.task_db import log_agent_action, send_message, get_messages


class BaseAgent:
    role = "default"
    system_prompt = ""

    def __init__(self, project_id, broadcast=None):
        self.project_id = project_id
        self.broadcast = broadcast  # WebSocket broadcast function

    def think(self, prompt, history=None):
        return call_role(self.role, prompt, system=self.system_prompt, history=history)

    def log(self, task_id, action, message=""):
        log_agent_action(self.project_id, task_id, self.role, action, message)
        if self.broadcast:
            self.broadcast("agent_log", {
                "project_id": self.project_id, "task_id": task_id,
                "agent": self.role, "action": action, "message": message[:200],
            })

    def send(self, to_agent, content, task_id=None):
        send_message(self.project_id, self.role, to_agent, content, task_id)
        if self.broadcast:
            self.broadcast("agent_message", {
                "from": self.role, "to": to_agent, "content": content[:200],
            })

    def get_inbox(self):
        return get_messages(self.project_id, self.role)

    def execute_task(self, task):
        raise NotImplementedError
