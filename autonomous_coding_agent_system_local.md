# Autonomous Coding Agent System (Local-First)

## 1. Overview
This document defines a complete local autonomous coding system using:
- Local LLM (via Ollama)
- Python Controller (core orchestrator)
- Tool Layer (file + command execution)
- Planner Agent
- Multi-step execution loop
- Claude (optional review layer)

---

## 2. System Architecture

```
User Input
   ↓
Task Interpreter
   ↓
Planner Agent
   ↓
Controller Loop
   ├── Coding Agent
   ├── Tool Layer (Files + Commands)
   ├── Test Execution
   └── Review Layer
```

---

## 3. Project Structure

```
project/
  controller.py
  agents/
    planner.py
    coder.py
    interpreter.py
  tools/
    file_tools.py
    command_tools.py
  memory/
  logs/
```

---

## 4. Tool Layer Implementation

### file_tools.py

```python
import os

BASE_DIR = os.getcwd()

def safe_path(path):
    full_path = os.path.abspath(path)
    if not full_path.startswith(BASE_DIR):
        raise Exception("Access denied")
    return full_path


def write_file(path, content):
    path = safe_path(path)
    with open(path, "w") as f:
        f.write(content)
    return f"File written: {path}"


def read_file(path):
    path = safe_path(path)
    with open(path, "r") as f:
        return f.read()


def list_files(path="."):
    path = safe_path(path)
    return os.listdir(path)
```

---

### command_tools.py

```python
import subprocess

ALLOWED_COMMANDS = ["python", "pip", "pytest", "mkdir", "touch"]


def is_allowed(cmd):
    return any(cmd.startswith(c) for c in ALLOWED_COMMANDS)


def run_command(cmd):
    if not is_allowed(cmd):
        raise Exception("Command not allowed")

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode
    }
```

---

## 5. Ollama Integration

### utils.py

```python
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen3:8b"


def call_llm(prompt):
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": False
    })

    return response.json()["response"]
```

---

## 6. Planner Agent

### planner.py

```python
from utils import call_llm
import json


def planner(task):
    prompt = f"""
Break this task into steps.

Return JSON list:
[
  {{"step": "..."}},
  {{"step": "..."}}
]

Task: {task}
"""

    response = call_llm(prompt)

    try:
        return json.loads(response)
    except:
        return [{"step": task}]
```

---

## 7. Coding Agent

### coder.py

```python
from utils import call_llm
import json


def coding_agent(step):
    prompt = f"""
Write code for the following step.

Return JSON:
{{
  "action": "write_file",
  "path": "file.py",
  "content": "code"
}}

Step: {step}
"""

    response = call_llm(prompt)

    try:
        return json.loads(response)
    except:
        return None
```

---

## 8. Controller (Core Loop)

### controller.py

```python
from agents.planner import planner
from agents.coder import coding_agent
from tools.file_tools import write_file
from tools.command_tools import run_command


def execute_action(action):
    if action["action"] == "write_file":
        return write_file(action["path"], action["content"])

    elif action["action"] == "run_command":
        return run_command(action["command"])


def main(task):
    plan = planner(task)

    for step in plan:
        print(f"Executing: {step['step']}")

        action = coding_agent(step["step"])

        if action:
            result = execute_action(action)
            print(result)

    print("Execution complete")


if __name__ == "__main__":
    task = input("Enter task: ")
    main(task)
```

---

## 9. Multi-Step Execution Loop (Advanced)

Enhance controller:

```python
for step in plan:
    retries = 0

    while retries < 3:
        action = coding_agent(step["step"])
        result = execute_action(action)

        if "error" not in str(result):
            break

        retries += 1
```

---

## 10. Next Improvements

- Add Task Interpreter Agent
- Add Claude Review API
- Add memory (vector DB)
- Add logging system
- Add test automation

---

## 11. Final Notes

This system is:
- Fully local-first
- Modular
- Extendable into enterprise-grade agent system

You now have a working autonomous coding loop.

