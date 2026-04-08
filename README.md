# 🤖 Autonomous Multi-Agent Coding System

A local-first, multi-agent autonomous coding system where AI agents collaborate to build software projects — from planning to code to testing to review.

## Architecture

```
User (Dashboard) → Problem Statement + Architecture + Phase Plan
                          ↓
                  ┌───────────────┐
                  │  📋 Lead Agent │  → Creates tasks, assigns to agents
                  └───────┬───────┘
          ┌───────────────┼───────────────┐
          ↓               ↓               ↓
    ┌──────────┐   ┌──────────┐   ┌──────────┐
    │💻 Coder  │   │🔍Reviewer│   │🧪 Tester │
    └──────────┘   └──────────┘   └──────────┘
          ↓               ↓               ↓
    ┌──────────┐   ┌──────────┐
    │🏗️Architect│   │✅ Checker │
    └──────────┘   └──────────┘
```

## Features

- **Multi-agent pipeline** — Lead, Coder, Architect, Reviewer, Tester, QA Checker, DevOps
- **Phase-based execution** — define phases, agents execute in order
- **Agent selection** — choose which agents work on each project
- **Custom instructions** — give specific instructions to each agent
- **Real-time dashboard** — React UI with live WebSocket updates
- **Pause/Resume** — control execution mid-flight
- **Inter-agent messaging** — agents communicate and coordinate
- **Self-correction** — failed commands trigger automatic fix attempts
- **Diff-based editing** — surgical code edits with fuzzy matching
- **Smart context** — relevance-based file loading, not full dump
- **Auto dependency install** — scans imports, installs missing packages
- **Multi-provider LLM** — Ollama, OpenAI, Anthropic, role-based routing
- **Config-driven** — swap models, roles, paths via `config.json`

## Tech Stack

| Component | Tech |
|-----------|------|
| Backend | Python, FastAPI, SQLite |
| Frontend | React, Vite |
| Real-time | WebSocket |
| LLM | Ollama (local), OpenAI, Anthropic |
| Models | gemma3:27b (planner), qwen2.5-coder:32b (coder), Claude (reviewer) |

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 22+
- [Ollama](https://ollama.ai)

### 1. Pull models

```bash
ollama pull qwen3:8b
ollama pull gemma3:27b          # optional: planner
ollama pull qwen2.5-coder:32b   # optional: best coder
```

### 2. Setup server

```bash
cd server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Setup dashboard

```bash
cd dashboard
npm install
```

### 4. Run (3 terminals)

```bash
# Terminal 1
ollama serve

# Terminal 2
cd server && source venv/bin/activate && python main.py

# Terminal 3
cd dashboard && npm run dev
```

Open **http://localhost:5173**

## Usage

1. Click **🚀 New Project**
2. Enter problem statement
3. Paste architecture doc + phase plan
4. Select agents to activate
5. Give instructions to each agent
6. Click **Execute** — watch agents build your project

## Configuration

Edit `server/config.json` to:
- Change models per role (`roles` section)
- Add API keys for OpenAI/Anthropic (`providers` section)
- Change project directories (`paths` section)
- Tune agent behavior (`agent` section)

## Project Structure

```
├── server/
│   ├── agents/          # Lead, Coder, Reviewer, Tester, Checker
│   ├── api/             # FastAPI REST endpoints
│   ├── core/            # Config, DB, LLM, Orchestrator
│   ├── tools/           # File & command tools
│   ├── ws/              # WebSocket manager
│   ├── main.py          # Entry point (port 8000)
│   └── config.json
├── dashboard/
│   └── src/
│       ├── components/  # StatsBar, TaskBoard, ActivityFeed, NewProject
│       └── hooks/       # useApi, useWebSocket
```

## License

MIT
