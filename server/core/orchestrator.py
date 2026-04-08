import os
import json
import threading
from core.config import get_config
from core.task_db import (
    get_project, get_project_tasks, get_next_task,
    get_project_stats, update_project, update_project_status,
)
from agents.lead import LeadAgent
from agents.coder import CoderAgent
from agents.reviewer import ReviewerAgent
from agents.tester import TesterAgent
from agents.checker import CheckerAgent
from tools.file_tools import set_project_dir
from ws.manager import manager

cfg = get_config()
PROJECTS_DIR = cfg["paths"]["projects_dir"]

_running = {}
_paused = set()

AGENT_MAP = {
    "lead": LeadAgent,
    "coder": CoderAgent,
    "architect": CoderAgent,
    "reviewer": ReviewerAgent,
    "tester": TesterAgent,
    "checker": CheckerAgent,
    "devops": CoderAgent,
}


def _broadcast(event, data):
    manager.sync_broadcast(event, data)


def run_project(project_id):
    project = get_project(project_id)
    if not project:
        return

    project_dir = os.path.join(PROJECTS_DIR, project["name"].lower().replace(" ", "-"))
    os.makedirs(project_dir, exist_ok=True)
    set_project_dir(project_dir)

    update_project_status(project_id, "running")
    _broadcast("project_started", {"id": project_id, "name": project["name"]})

    active_agents = project.get("active_agents", [])
    instructions = project.get("agent_instructions", {})

    # Initialize only selected agents
    agents = {}
    for role in active_agents:
        cls = AGENT_MAP.get(role)
        if cls:
            agent = cls(project_id, _broadcast)
            # Inject user instructions into system prompt
            if role in instructions and instructions[role]:
                agent.system_prompt += f"\n\nUser instructions for you:\n{instructions[role]}"
            agents[role] = agent

    # Lead is always active
    if "lead" not in agents:
        agents["lead"] = LeadAgent(project_id, _broadcast)
        if "lead" in instructions:
            agents["lead"].system_prompt += f"\n\nUser instructions:\n{instructions['lead']}"

    # Parse phases from phase_plan
    phases = _parse_phases(project.get("phase_plan", ""))
    if not phases:
        phases = [{"name": "main", "description": project.get("problem_statement", "")}]

    # Execute phase by phase
    for phase in phases:
        if project_id in _paused:
            _broadcast("project_paused", {"id": project_id, "phase": phase["name"]})
            while project_id in _paused:
                import time
                time.sleep(2)

        phase_name = phase["name"]
        update_project(project_id, current_phase=phase_name)
        _broadcast("phase", {"project_id": project_id, "phase": phase_name, "description": phase.get("description", "")})

        # Lead creates tasks for this phase
        lead = agents["lead"]
        context = f"Phase: {phase_name}\nDescription: {phase.get('description', '')}\nProblem: {project['problem_statement']}\nArchitecture:\n{project.get('architecture', '')}"
        tasks = lead.create_plan(context, project.get("architecture", ""))

        # Tag tasks with phase
        from core.task_db import get_db
        conn = get_db()
        for t in tasks:
            conn.execute("UPDATE tasks SET phase = ? WHERE id = ?", (phase_name, t["id"]))
        conn.commit()
        conn.close()

        _broadcast("plan_created", {"project_id": project_id, "phase": phase_name, "task_count": len(tasks)})

        # Execute tasks in this phase
        max_rounds = cfg["agent"].get("max_rounds", 20)
        for _ in range(max_rounds):
            if project_id in _paused:
                _broadcast("project_paused", {"id": project_id})
                while project_id in _paused:
                    import time
                    time.sleep(2)

            stats = get_project_stats(project_id)
            phase_tasks = get_project_tasks(project_id, phase=phase_name)
            phase_pending = sum(1 for t in phase_tasks if t["status"] == "pending")
            phase_active = sum(1 for t in phase_tasks if t["status"] == "in_progress")

            _broadcast("stats", {"project_id": project_id, "phase": phase_name, **stats})

            if phase_pending == 0 and phase_active == 0:
                break

            # Each active agent picks up their tasks
            for role, agent in agents.items():
                if role == "lead":
                    continue
                task = get_next_task(project_id, role, phase=phase_name)
                if task:
                    _broadcast("task_started", {"task_id": task["id"], "agent": role, "title": task["title"], "phase": phase_name})
                    agent.execute_task(task)
                    _broadcast("task_done", {"task_id": task["id"], "agent": role})

            # Lead reviews failures
            phase_failed = sum(1 for t in get_project_tasks(project_id, phase=phase_name) if t["status"] == "failed")
            phase_pending_now = sum(1 for t in get_project_tasks(project_id, phase=phase_name) if t["status"] == "pending")
            if phase_failed > 0 and phase_pending_now == 0:
                lead.check_progress()

        _broadcast("phase_done", {"project_id": project_id, "phase": phase_name})

    # Final verification if checker is active
    if "checker" in agents:
        _broadcast("phase", {"project_id": project_id, "phase": "verification"})
        agents["checker"].verify_all(project_id)

    stats = get_project_stats(project_id)
    status = "completed" if stats["failed"] == 0 and stats["pending"] == 0 else "needs_attention"
    update_project_status(project_id, status)
    _broadcast("project_done", {"project_id": project_id, "status": status, **stats})

    _running.pop(project_id, None)


def _parse_phases(phase_plan):
    """Parse phase plan text into structured phases."""
    if not phase_plan or not phase_plan.strip():
        return []
    phases = []
    current = None
    for line in phase_plan.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        # Detect phase headers: "Phase 1: ...", "## Phase 1", "1. Phase name"
        lower = line.lower()
        is_header = (
            lower.startswith("phase ") or
            lower.startswith("## ") or
            lower.startswith("# ") or
            (len(line) > 2 and line[0].isdigit() and line[1] in ".)")
        )
        if is_header:
            if current:
                phases.append(current)
            name = line.lstrip("#").lstrip("0123456789.)- ").strip()
            current = {"name": name, "description": ""}
        elif current:
            current["description"] += line + "\n"
    if current:
        phases.append(current)
    return phases


def start_project_async(project_id):
    if project_id in _running:
        return False
    _paused.discard(project_id)
    t = threading.Thread(target=run_project, args=(project_id,), daemon=True)
    _running[project_id] = t
    t.start()
    return True


def pause_project(project_id):
    _paused.add(project_id)
    return True


def resume_project(project_id):
    _paused.discard(project_id)
    return True


def is_running(project_id):
    return project_id in _running and _running[project_id].is_alive()


def is_paused(project_id):
    return project_id in _paused
