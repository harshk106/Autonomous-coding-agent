from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List, Dict
from core.task_db import (
    create_project, get_project, list_projects, get_project_tasks,
    get_project_stats, get_agent_logs, get_messages, update_project,
)
from core.orchestrator import start_project_async, pause_project, resume_project, is_running, is_paused
from core.config import get_config

router = APIRouter(prefix="/api")

AVAILABLE_AGENTS = [
    {"id": "lead", "name": "Lead / PM", "icon": "📋", "description": "Breaks project into tasks, assigns work, tracks progress"},
    {"id": "architect", "name": "Architect", "icon": "🏗️", "description": "Designs system structure, APIs, DB schema"},
    {"id": "coder", "name": "Coder", "icon": "💻", "description": "Writes implementation code"},
    {"id": "tester", "name": "Tester", "icon": "🧪", "description": "Writes and runs tests"},
    {"id": "reviewer", "name": "Reviewer", "icon": "🔍", "description": "Reviews code quality and security"},
    {"id": "checker", "name": "QA Checker", "icon": "✅", "description": "Validates completed tasks actually work"},
    {"id": "devops", "name": "DevOps", "icon": "📦", "description": "Handles dependencies, configs, deployment"},
]


class ProjectCreate(BaseModel):
    name: str
    problem_statement: str
    architecture: Optional[str] = ""
    phase_plan: Optional[str] = ""
    active_agents: List[str] = ["lead", "coder", "reviewer"]
    agent_instructions: Dict[str, str] = {}


class ProjectUpdate(BaseModel):
    active_agents: Optional[List[str]] = None
    agent_instructions: Optional[Dict[str, str]] = None
    phase_plan: Optional[str] = None
    architecture: Optional[str] = None


class InstructionUpdate(BaseModel):
    agent: str
    instruction: str


# ── Agents ──

@router.get("/agents")
def api_available_agents():
    return AVAILABLE_AGENTS


# ── Projects ──

@router.get("/projects")
def api_list_projects():
    projects = list_projects()
    for p in projects:
        p["stats"] = get_project_stats(p["id"])
        p["running"] = is_running(p["id"])
        p["paused"] = is_paused(p["id"])
    return projects


@router.post("/projects")
def api_create_project(body: ProjectCreate):
    pid = create_project(
        body.name, body.problem_statement, body.architecture,
        body.phase_plan, body.active_agents, body.agent_instructions)
    return {"id": pid}


@router.get("/projects/{pid}")
def api_get_project(pid: int):
    p = get_project(pid)
    if not p:
        return {"error": "Not found"}
    p["stats"] = get_project_stats(pid)
    p["running"] = is_running(pid)
    p["paused"] = is_paused(pid)
    return p


@router.put("/projects/{pid}")
def api_update_project(pid: int, body: ProjectUpdate):
    updates = {k: v for k, v in body.dict().items() if v is not None}
    if updates:
        update_project(pid, **updates)
    return {"ok": True}


@router.post("/projects/{pid}/instructions")
def api_add_instruction(pid: int, body: InstructionUpdate):
    p = get_project(pid)
    if not p:
        return {"error": "Not found"}
    instructions = p.get("agent_instructions", {})
    instructions[body.agent] = body.instruction
    update_project(pid, agent_instructions=instructions)
    return {"ok": True}


# ── Execution control ──

@router.post("/projects/{pid}/start")
def api_start_project(pid: int):
    return {"started": start_project_async(pid)}


@router.post("/projects/{pid}/pause")
def api_pause_project(pid: int):
    return {"paused": pause_project(pid)}


@router.post("/projects/{pid}/resume")
def api_resume_project(pid: int):
    return {"resumed": resume_project(pid)}


# ── Data ──

@router.get("/projects/{pid}/tasks")
def api_get_tasks(pid: int, status: Optional[str] = None, phase: Optional[str] = None):
    return get_project_tasks(pid, status, phase)


@router.get("/projects/{pid}/stats")
def api_get_stats(pid: int):
    return get_project_stats(pid)


@router.get("/projects/{pid}/logs")
def api_get_logs(pid: int, limit: int = 100):
    return get_agent_logs(pid, limit)


@router.get("/projects/{pid}/messages")
def api_get_messages(pid: int, limit: int = 50):
    return get_messages(pid, limit=limit)


@router.get("/config")
def api_get_config():
    cfg = get_config()
    safe = {**cfg}
    for p in safe.get("providers", {}).values():
        if p.get("api_key"):
            p["api_key"] = "***"
    return safe
