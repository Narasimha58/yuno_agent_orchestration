# ⚡ Yuno AI — Agent Orchestration Platform

> Build, configure, and orchestrate collaborative AI agents — with a visual workflow builder, real-time monitoring, Telegram integration, and Groq-powered multi-agent execution.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Yuno AI Platform                            │
│                                                                     │
│  ┌──────────────────────┐        ┌────────────────────────────────┐ │
│  │   React Frontend     │◄──────►│     FastAPI Backend            │ │
│  │  (Vite + React Flow) │ REST + │  ┌──────────────────────────┐ │ │
│  │                      │  WS   │  │  LangGraph Agent Runtime  │ │ │
│  │  • Agent CRUD        │        │  │  (Groq LLMs)             │ │ │
│  │  • Visual Workflow   │        │  │                          │ │ │
│  │    Builder           │        │  │  • ReAct loop            │ │ │
│  │  • Live Monitor      │        │  │  • Tool execution        │ │ │
│  │  • Message History   │        │  │  • Memory injection      │ │ │
│  │  • Templates         │        │  └──────────────────────────┘ │ │
│  └──────────────────────┘        │  ┌──────────────────────────┐ │ │
│                                   │  │  Workflow Executor        │ │ │
│  ┌───────────────────────┐        │  │  (Async DAG runner)      │ │ │
│  │  Telegram Bot         │◄──────►│  └──────────────────────────┘ │ │
│  │  (python-telegram-bot)│        │  ┌──────────────────────────┐ │ │
│  └───────────────────────┘        │  │  APScheduler             │ │ │
│                                   │  │  (Cron-based runs)        │ │ │
│                                   │  └──────────────────────────┘ │ │
│                                   │  ┌──────────────────────────┐ │ │
│                                   │  │  SQLite + SQLAlchemy      │ │ │
│                                   │  │  (Async persistence)      │ │ │
│                                   │  └──────────────────────────┘ │ │
│                                   └────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Key Architecture Decisions

### Why Groq?
Groq provides **ultra-fast inference** (up to 800 tokens/second) at extremely low cost via their LPU (Language Processing Unit) hardware. This is ideal for multi-agent workflows where multiple sequential agent calls would otherwise be slow. Models available: Llama 3 8B/70B, Mixtral 8x7B, Gemma 7B — all via a single API key.

### Why LangGraph?
LangGraph provides a **stateful graph execution model** that maps perfectly to agent workflows:
- Each node is an LLM call with optional tool use
- Edges define routing logic (conditional or unconditional)
- Built-in ReAct loop: LLM → tools → LLM → ... → END
- Native async support for concurrent agent execution

### Why FastAPI + SQLite?
- **FastAPI**: async-native, automatic OpenAPI docs, WebSocket support built-in
- **SQLite + aiosqlite**: zero-config, fully async, sufficient for orchestration workloads; swap to PostgreSQL by changing `DATABASE_URL` in `.env`

### Why React Flow?
Industry-standard visual graph library with drag-and-drop, custom nodes, and edge routing — exactly the right tool for a visual workflow builder.

---

## Features

| Feature | Details |
|---|---|
| **Agent CRUD** | Name, role, system prompt, model, tools, channels, color, emoji |
| **6 configurable dimensions** | Personality, tools, memory, schedule, guardrails, channels |
| **Visual Workflow Builder** | Drag-and-drop React Flow canvas; connect agents with edges |
| **Conditional edges** | `contains:keyword` / `not_contains:keyword` routing |
| **3 template workflows** | Research & Write, Code Review Pipeline, Customer Support Triage |
| **Telegram integration** | Full bot with polling; any agent can be connected to Telegram |
| **Persistent memory** | Per-agent memory store; injected into system prompt context |
| **Scheduled runs** | APScheduler with cron expressions |
| **Real-time monitoring** | WebSocket event stream; live logs, inter-agent messages |
| **Cost tracking** | Per-run token counts and USD cost estimates |
| **6 built-in tools** | calculator, web_search, get_current_time, http_request, json_formatter, text_summarizer |

---

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- A [Groq API key](https://console.groq.com/) (free tier available)

### 1. Setup

```bash
git clone <repo>
cd yuno-ai-platform
./setup.sh
```

### 2. Configure

Edit `backend/.env`:
```bash
GROQ_API_KEY=gsk_your_key_here

# Optional: Telegram
TELEGRAM_BOT_TOKEN=your_bot_token
```

**Get a Groq API key** (free, takes 30 seconds):
1. Go to https://console.groq.com/
2. Sign up → API Keys → Create key
3. Paste into `.env`

**Set up Telegram** (optional):
1. Message `@BotFather` on Telegram → `/newbot`
2. Copy the token → paste into `.env` as `TELEGRAM_BOT_TOKEN`
3. Create an agent in the UI with `telegram` in its channels list
4. Message your bot — it routes to the telegram-enabled agent automatically

### 3. Start

```bash
./start.sh
```

- **UI**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## Project Structure

```
yuno-ai-platform/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app + lifespan
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic settings
│   │   │   ├── database.py         # Async SQLAlchemy
│   │   │   └── ws_manager.py       # WebSocket broadcast manager
│   │   ├── models/
│   │   │   ├── agent.py            # Agent SQLAlchemy model
│   │   │   ├── workflow.py         # Workflow model
│   │   │   ├── execution.py        # Execution run model
│   │   │   └── message.py          # Message history model
│   │   ├── agents/
│   │   │   ├── runtime.py          # LangGraph ReAct agent runtime
│   │   │   ├── workflow_executor.py # Multi-agent DAG executor
│   │   │   ├── tools.py            # LangChain tool registry
│   │   │   └── schemas.py          # Pydantic request/response schemas
│   │   ├── api/
│   │   │   ├── agents.py           # Agent CRUD + run endpoint
│   │   │   ├── workflows.py        # Workflow CRUD + execute
│   │   │   ├── executions.py       # Execution history
│   │   │   ├── messages.py         # Message history
│   │   │   ├── templates.py        # Pre-built templates
│   │   │   └── websocket.py        # WS endpoints
│   │   └── services/
│   │       ├── telegram_bot.py     # Telegram bot integration
│   │       └── scheduler.py        # APScheduler cron runner
│   ├── tests/
│   │   └── test_critical_paths.py  # Agent CRUD, workflow, tool tests
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   └── src/
│       ├── App.jsx                 # Layout + routing
│       ├── store/index.js          # Zustand global state
│       ├── hooks/useWebSocket.js   # Live WS event handler
│       ├── utils/api.js            # Axios client
│       ├── components/
│       │   ├── common/UI.jsx       # Design system components
│       │   ├── agents/AgentFormModal.jsx
│       │   └── agents/AgentChatModal.jsx
│       └── pages/
│           ├── AgentsPage.jsx      # Agent management
│           ├── WorkflowsPage.jsx   # Visual workflow builder
│           ├── MonitorPage.jsx     # Live monitoring + logs
│           ├── MessagesPage.jsx    # Message history
│           └── TemplatesPage.jsx   # Template library
│
├── setup.sh                        # One-command setup
├── start.sh                        # Launch both services
└── README.md
```

---

## Running Tests

```bash
cd backend
source venv/bin/activate
pytest tests/ -v
```

Tests cover:
- Agent CRUD (create, read, update, delete)
- Workflow creation and listing
- Template listing and retrieval
- Tool unit tests (calculator, time, JSON)
- Health endpoint

---

## Adding a New Workflow Template

Edit `backend/app/api/templates.py` and add to the `TEMPLATES` list:

```python
{
    "id": "template_my_new_one",
    "name": "My New Template",
    "description": "What it does",
    "category": "my_category",
    "icon": "🎯",
    "nodes": [
        {
            "id": "node_agent_a",
            "agent_id": "__AGENT_A__",
            "label": "Agent A",
            "task": "Do thing X",
            "position": {"x": 100, "y": 200},
        },
        # ... more nodes
    ],
    "edges": [
        {"id": "e1", "source": "node_agent_a", "target": "node_agent_b", "condition": ""},
    ],
    "suggested_agents": {
        "__AGENT_A__": {
            "name": "Agent A",
            "role": "Specialist",
            "system_prompt": "You are...",
            "model": "llama3-70b-8192",
            "tools": [],
            "avatar_emoji": "🎯",
            "color": "#6366f1",
        },
    },
}
```

---

## Adding a New Messaging Channel

1. Create `backend/app/services/<channel>_service.py` following the pattern of `telegram_bot.py`:
   - Implement `start()` / `stop()` async methods
   - On message received: call `run_agent()` and send reply
   - Persist messages to DB

2. Register in `backend/app/main.py` lifespan

3. Add the channel name to `CHANNELS` in `frontend/src/components/agents/AgentFormModal.jsx`

---

## Adding a New Tool

Edit `backend/app/agents/tools.py`:

```python
@tool
def my_tool(param: str) -> str:
    """Description shown to the LLM."""
    # implementation
    return result

# Add to registry
TOOL_REGISTRY["my_tool"] = my_tool
TOOL_DESCRIPTIONS["my_tool"] = "What this tool does"
```

The tool is immediately available in the UI's tool selector for all agents.

---

## Groq Models Available

| Model | Context | Best for |
|---|---|---|
| `llama3-8b-8192` | 8K | Fast, everyday tasks |
| `llama3-70b-8192` | 8K | Complex reasoning |
| `llama-3.1-8b-instant` | 128K | Long context, fast |
| `llama-3.3-70b-versatile` | 128K | Best quality |
| `mixtral-8x7b-32768` | 32K | Long documents |
| `gemma-7b-it` | 8K | Lightweight |

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| LLM | **Groq** (Llama 3, Mixtral) | Ultra-fast inference, free tier |
| Agent Runtime | **LangGraph** | Stateful ReAct graphs, async-native |
| Backend | **FastAPI** + Python | Async-first, auto OpenAPI docs |
| Database | **SQLite + SQLAlchemy** async | Zero-config, swap to PG easily |
| Real-time | **WebSockets** (native FastAPI) | Live logs + event streaming |
| Scheduler | **APScheduler** | Cron-based scheduled agent runs |
| Telegram | **python-telegram-bot** | Mature, async-compatible |
| Frontend | **React** + Vite | Fast HMR, modern |
| State | **Zustand** | Minimal, no boilerplate |
| Workflow UI | **React Flow (@xyflow)** | Industry-standard graph editor |
| Styling | **Tailwind CSS** + CSS variables | Dark theme, design tokens |
