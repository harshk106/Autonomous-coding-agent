import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            problem_statement TEXT,
            architecture TEXT,
            phase_plan TEXT,
            active_agents TEXT DEFAULT '[]',
            agent_instructions TEXT DEFAULT '{}',
            status TEXT DEFAULT 'setup',
            current_phase TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            phase TEXT,
            title TEXT NOT NULL,
            description TEXT,
            type TEXT DEFAULT 'code',
            assigned_to TEXT,
            status TEXT DEFAULT 'pending',
            priority INTEGER DEFAULT 0,
            parent_task_id INTEGER,
            result TEXT,
            files_changed TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            started_at TEXT,
            completed_at TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        );
        CREATE TABLE IF NOT EXISTS agent_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            task_id INTEGER,
            agent_role TEXT NOT NULL,
            action TEXT NOT NULL,
            message TEXT,
            timestamp TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            from_agent TEXT NOT NULL,
            to_agent TEXT NOT NULL,
            content TEXT NOT NULL,
            task_id INTEGER,
            timestamp TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit()
    conn.close()


# ── Projects ──

def create_project(name, problem_statement, architecture="", phase_plan="", active_agents=None, agent_instructions=None):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO projects (name, problem_statement, architecture, phase_plan, active_agents, agent_instructions) VALUES (?,?,?,?,?,?)",
        (name, problem_statement, architecture, phase_plan,
         json.dumps(active_agents or []), json.dumps(agent_instructions or {})))
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid


def get_project(pid):
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (pid,)).fetchone()
    conn.close()
    if not row:
        return None
    p = dict(row)
    p["active_agents"] = json.loads(p.get("active_agents") or "[]")
    p["agent_instructions"] = json.loads(p.get("agent_instructions") or "{}")
    return p


def list_projects():
    conn = get_db()
    rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    conn.close()
    projects = []
    for r in rows:
        p = dict(r)
        p["active_agents"] = json.loads(p.get("active_agents") or "[]")
        p["agent_instructions"] = json.loads(p.get("agent_instructions") or "{}")
        projects.append(p)
    return projects


def update_project(pid, **kwargs):
    conn = get_db()
    sets, vals = [], []
    for k, v in kwargs.items():
        if k in ("active_agents", "agent_instructions") and not isinstance(v, str):
            v = json.dumps(v)
        sets.append(f"{k} = ?")
        vals.append(v)
    sets.append("updated_at = datetime('now')")
    vals.append(pid)
    conn.execute(f"UPDATE projects SET {', '.join(sets)} WHERE id = ?", vals)
    conn.commit()
    conn.close()


def update_project_status(pid, status):
    update_project(pid, status=status)


# ── Tasks ──

def create_task(project_id, title, description="", task_type="code", assigned_to=None, priority=0, phase=None, parent_task_id=None):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO tasks (project_id, phase, title, description, type, assigned_to, priority, parent_task_id) VALUES (?,?,?,?,?,?,?,?)",
        (project_id, phase, title, description, task_type, assigned_to, priority, parent_task_id))
    tid = cur.lastrowid
    conn.commit()
    conn.close()
    return tid


def get_task(tid):
    conn = get_db()
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (tid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_project_tasks(pid, status=None, phase=None):
    conn = get_db()
    q = "SELECT * FROM tasks WHERE project_id = ?"
    params = [pid]
    if status:
        q += " AND status = ?"
        params.append(status)
    if phase:
        q += " AND phase = ?"
        params.append(phase)
    q += " ORDER BY priority DESC, id"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_task_status(tid, status, result=None, files_changed=None):
    conn = get_db()
    now = datetime.now().isoformat()
    if status == "in_progress":
        conn.execute("UPDATE tasks SET status = ?, started_at = ? WHERE id = ?", (status, now, tid))
    elif status in ("done", "failed"):
        conn.execute("UPDATE tasks SET status = ?, result = ?, files_changed = ?, completed_at = ? WHERE id = ?",
                      (status, result, json.dumps(files_changed) if files_changed else None, now, tid))
    else:
        conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, tid))
    conn.commit()
    conn.close()


def get_next_task(pid, agent_role, phase=None):
    conn = get_db()
    q = "SELECT * FROM tasks WHERE project_id = ? AND assigned_to = ? AND status = 'pending'"
    params = [pid, agent_role]
    if phase:
        q += " AND phase = ?"
        params.append(phase)
    q += " ORDER BY priority DESC, id LIMIT 1"
    row = conn.execute(q, params).fetchone()
    conn.close()
    return dict(row) if row else None


def get_project_stats(pid):
    conn = get_db()
    r = lambda s: conn.execute("SELECT COUNT(*) FROM tasks WHERE project_id = ? AND status = ?", (pid, s)).fetchone()[0]
    total = conn.execute("SELECT COUNT(*) FROM tasks WHERE project_id = ?", (pid,)).fetchone()[0]
    stats = {"total": total, "done": r("done"), "in_progress": r("in_progress"), "failed": r("failed"), "pending": r("pending")}
    conn.close()
    return stats


# ── Logs & Messages ──

def log_agent_action(pid, tid, role, action, message=""):
    conn = get_db()
    conn.execute("INSERT INTO agent_logs (project_id, task_id, agent_role, action, message) VALUES (?,?,?,?,?)",
                  (pid, tid, role, action, message[:2000]))
    conn.commit()
    conn.close()


def get_agent_logs(pid, limit=50):
    conn = get_db()
    rows = conn.execute("SELECT * FROM agent_logs WHERE project_id = ? ORDER BY timestamp DESC LIMIT ?", (pid, limit)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def send_message(pid, from_agent, to_agent, content, task_id=None):
    conn = get_db()
    conn.execute("INSERT INTO messages (project_id, from_agent, to_agent, content, task_id) VALUES (?,?,?,?,?)",
                  (pid, from_agent, to_agent, content, task_id))
    conn.commit()
    conn.close()


def get_messages(pid, agent_role=None, limit=20):
    conn = get_db()
    if agent_role:
        rows = conn.execute("SELECT * FROM messages WHERE project_id = ? AND to_agent = ? ORDER BY timestamp DESC LIMIT ?", (pid, agent_role, limit)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM messages WHERE project_id = ? ORDER BY timestamp DESC LIMIT ?", (pid, limit)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


init_db()
