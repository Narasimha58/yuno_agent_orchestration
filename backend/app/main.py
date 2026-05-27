"""
Yuno AI — Agent Orchestration Platform
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db
from app.api import agents, workflows, executions, messages, websocket, templates
from app.services.scheduler import scheduler_service
from app.services.telegram_bot import telegram_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DESCRIPTION = """
## ⚡ Yuno AI — Agent Orchestration Platform

Build, configure, and run collaborative AI agents powered by **Groq** (Llama 3, Mixtral).

### Features
- 🤖 **Agent CRUD** — create agents with custom tools, memory, and channel integrations  
- 🔗 **Workflow Builder** — connect agents into DAG pipelines with conditional edges
- 📎 **File Attachments** — send PDF, DOCX, XLSX, CSV, images to agents for analysis
- 🔧 **8 Built-in Tools** — web search, calculator, HTTP requests, Python REPL, CSV/JSON analysis
- 📡 **Real-time WebSocket** — live execution logs and agent updates
- 📅 **Scheduled Runs** — cron-based agent scheduling via APScheduler
- ✈️ **Telegram Bot** — route messages to agents through Telegram

### Authentication
No authentication required for local development. Set `SECRET_KEY` in `.env` for production.

### WebSocket
Connect to `/ws/live` for real-time events. Connect to `/ws/execution/{id}` for specific run updates.

### Models Available (Groq)
| Model | Speed | Quality | Context |
|-------|-------|---------|---------|
| `llama3-8b-8192` | ⚡⚡⚡ | ⭐⭐⭐ | 8K |
| `llama3-70b-8192` | ⚡⚡ | ⭐⭐⭐⭐⭐ | 8K |
| `llama-3.1-8b-instant` | ⚡⚡⚡ | ⭐⭐⭐ | 128K |
| `llama-3.3-70b-versatile` | ⚡⚡ | ⭐⭐⭐⭐⭐ | 128K |
| `mixtral-8x7b-32768` | ⚡⚡ | ⭐⭐⭐⭐ | 32K |
| `gemma-7b-it` | ⚡⚡⚡ | ⭐⭐⭐ | 8K |
"""

TAGS = [
    {"name": "agents",     "description": "Create and manage AI agents. Each agent has a model, tools, memory, and channel configuration."},
    {"name": "workflows",  "description": "Build and execute multi-agent pipelines. Nodes are agents; edges define message routing."},
    {"name": "executions", "description": "History of all agent and workflow runs — status, tokens, cost, logs."},
    {"name": "messages",   "description": "Message history across all channels (UI, Telegram, internal workflow messages)."},
    {"name": "templates",  "description": "Pre-built workflow templates — instantiate a full multi-agent system in one click."},
    {"name": "websocket",  "description": "Real-time WebSocket endpoints for live updates."},
    {"name": "health",     "description": "Health and status endpoints."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Yuno AI Platform starting up...")
    await init_db()
    await scheduler_service.start()
    if settings.TELEGRAM_BOT_TOKEN:
        await telegram_service.start()
        logger.info("✅ Telegram bot started")
    yield
    logger.info("🛑 Shutting down...")
    await scheduler_service.stop()
    if settings.TELEGRAM_BOT_TOKEN:
        await telegram_service.stop()


app = FastAPI(
    title="Yuno AI — Agent Orchestration Platform",
    description=DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
    openapi_tags=TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "Yuno AI",
        "url": "http://localhost:3000",
    },
    license_info={
        "name": "MIT",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(agents.router,     prefix="/api/agents",     tags=["agents"])
app.include_router(workflows.router,  prefix="/api/workflows",  tags=["workflows"])
app.include_router(executions.router, prefix="/api/executions", tags=["executions"])
app.include_router(messages.router,   prefix="/api/messages",   tags=["messages"])
app.include_router(templates.router,  prefix="/api/templates",  tags=["templates"])
app.include_router(websocket.router,  prefix="/ws",             tags=["websocket"])


@app.get("/health", tags=["health"], summary="Health check", description="Returns server status and version.")
async def health():
    return {
        "status": "ok",
        "version": "1.0.0",
        "groq_configured": bool(settings.GROQ_API_KEY),
        "telegram_enabled": bool(settings.TELEGRAM_BOT_TOKEN),
    }


@app.get("/", tags=["health"], summary="API root", include_in_schema=False)
async def root():
    return {
        "name": "Yuno AI Agent Orchestration Platform",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "ui": "http://localhost:3000",
    }
