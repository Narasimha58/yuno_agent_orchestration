"""
Agents REST API — CRUD + run endpoint (with file attachment support).
"""
import logging
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.agent import Agent
from app.models.execution import Execution
from app.models.message import Message
from app.agents.schemas import AgentCreate, AgentUpdate
from app.agents.tools import TOOL_REGISTRY, TOOL_DESCRIPTIONS, TOOL_CATEGORIES
from app.agents.runtime import run_agent
from app.agents.file_parser import parse_file, build_file_context
from app.core.ws_manager import ws_manager

logger = logging.getLogger(__name__)
router = APIRouter()


def agent_to_dict(agent: Agent) -> dict:
    return {
        "id": agent.id,
        "name": agent.name,
        "role": agent.role,
        "system_prompt": agent.system_prompt,
        "model": agent.model,
        "personality": agent.personality or {},
        "tools": agent.tools or [],
        "memory_enabled": agent.memory_enabled,
        "memory_config": agent.memory_config or {},
        "memory_store": agent.memory_store or {},
        "schedule_enabled": agent.schedule_enabled,
        "schedule_cron": agent.schedule_cron,
        "schedule_task": agent.schedule_task,
        "max_tokens_per_run": agent.max_tokens_per_run,
        "max_iterations": agent.max_iterations,
        "temperature": agent.temperature,
        "guardrails": agent.guardrails or {},
        "channels": agent.channels or [],
        "channel_config": agent.channel_config or {},
        "skills": agent.skills or [],
        "is_active": agent.is_active,
        "status": agent.status,
        "total_runs": agent.total_runs,
        "total_tokens_used": agent.total_tokens_used,
        "total_cost_usd": agent.total_cost_usd,
        "avatar_emoji": agent.avatar_emoji,
        "color": agent.color,
        "created_at": agent.created_at.isoformat(),
        "updated_at": agent.updated_at.isoformat(),
    }


@router.get(
    "",
    response_model=List[dict],
    summary="List all agents",
    description="Returns all configured agents ordered by creation date (newest first).",
)
async def list_agents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).order_by(Agent.created_at.desc()))
    return [agent_to_dict(a) for a in result.scalars().all()]


@router.post(
    "",
    response_model=dict,
    status_code=201,
    summary="Create a new agent",
    description="""
Create a new AI agent with full configuration.

**Model options (Groq):** `llama3-8b-8192`, `llama3-70b-8192`, `mixtral-8x7b-32768`, 
`llama-3.1-8b-instant`, `llama-3.3-70b-versatile`, `gemma-7b-it`

**Available tools:** calculator, get_current_datetime, web_search, http_request, 
json_tool, text_analysis, csv_analysis, python_repl

**Channel options:** telegram, slack, whatsapp
""",
)
async def create_agent(payload: AgentCreate, db: AsyncSession = Depends(get_db)):
    agent = Agent(
        name=payload.name,
        role=payload.role,
        system_prompt=payload.system_prompt,
        model=payload.model,
        personality=payload.personality.model_dump(),
        tools=payload.tools,
        memory_enabled=payload.memory_enabled,
        memory_config=payload.memory_config.model_dump(),
        schedule_enabled=payload.schedule_enabled,
        schedule_cron=payload.schedule_cron,
        schedule_task=payload.schedule_task,
        max_tokens_per_run=payload.max_tokens_per_run,
        max_iterations=payload.max_iterations,
        temperature=payload.temperature,
        guardrails=payload.guardrails.model_dump(),
        channels=payload.channels,
        channel_config=payload.channel_config,
        skills=payload.skills,
        avatar_emoji=payload.avatar_emoji,
        color=payload.color,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    await ws_manager.broadcast("agent_created", agent_to_dict(agent))
    return agent_to_dict(agent)


@router.get(
    "/{agent_id}",
    response_model=dict,
    summary="Get agent by ID",
    description="Returns full agent configuration including memory store and stats.",
)
async def get_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    return agent_to_dict(agent)


@router.patch(
    "/{agent_id}",
    response_model=dict,
    summary="Update agent",
    description="Partial update — only provided fields are changed. Broadcasts `agent_updated` over WebSocket.",
)
async def update_agent(agent_id: str, payload: AgentUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(agent, k, v)
    agent.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(agent)
    await ws_manager.broadcast("agent_updated", agent_to_dict(agent))
    return agent_to_dict(agent)


@router.delete(
    "/{agent_id}",
    status_code=204,
    summary="Delete agent",
    description="Permanently deletes the agent and all associated data.",
)
async def delete_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    await db.delete(agent)
    await db.commit()
    await ws_manager.broadcast("agent_deleted", {"id": agent_id})


@router.post(
    "/{agent_id}/run",
    response_model=dict,
    summary="Run agent (with optional file attachments)",
    description="""
Send a message to an agent and get a response. Supports file attachments.

**File types supported:** PDF, DOCX, XLSX, CSV, TXT, MD, JSON, PNG, JPG, JPEG, WEBP, 
Python/JS/TS/HTML/CSS/YAML/SQL and other code files.

The agent will receive the extracted text content of all attached files as part of the context.

**Request (multipart/form-data):**
- `message` (required) — the user message
- `channel` (optional) — ui, telegram, slack (default: ui)  
- `files` (optional, multiple) — file attachments

**Response:**
- `response` — agent's text response
- `tokens` — token usage breakdown
- `cost_usd` — estimated API cost
- `files_processed` — list of parsed file names
- `execution_id` — ID to track this run in Monitor
""",
)
async def run_agent_endpoint(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    message: str = Form(..., description="The message to send to the agent"),
    channel: str = Form("ui", description="Channel: ui, telegram, slack"),
    channel_chat_id: Optional[str] = Form(None),
    files: List[UploadFile] = File(default=[], description="Optional file attachments (PDF, DOCX, CSV, images, etc.)"),
):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    if not agent.is_active:
        raise HTTPException(status_code=400, detail="Agent is inactive")

    # ── Parse any uploaded files ──────────────────────────────────────────
    parsed_files = []
    file_errors = []
    for upload in (files or []):
        if upload.filename:
            try:
                content = await upload.read()
                parsed = parse_file(upload.filename, content)
                parsed["filename"] = upload.filename
                parsed["size_bytes"] = len(content)
                parsed_files.append(parsed)
            except Exception as e:
                file_errors.append(f"{upload.filename}: {e}")
                logger.error(f"Failed to parse file {upload.filename}: {e}")

    # Build file context to inject
    file_context = build_file_context(parsed_files)
    full_message = message
    if file_context:
        full_message = message + "\n" + file_context

    # ── Create execution record ───────────────────────────────────────────
    execution = Execution(
        agent_id=agent_id,
        status="running",
        trigger="manual",
        trigger_source=channel,
        input_data={
            "message": message,
            "channel": channel,
            "files": [{"name": f["filename"], "type": f["type"]} for f in parsed_files],
        },
        started_at=datetime.utcnow(),
    )
    db.add(execution)
    await db.commit()
    await db.refresh(execution)

    # Save user message
    user_msg = Message(
        execution_id=execution.id,
        sender_id=channel_chat_id or "user",
        sender_name="User",
        sender_type="user",
        recipient_id=agent_id,
        recipient_name=agent.name,
        content=message + (f"\n[{len(parsed_files)} file(s) attached]" if parsed_files else ""),
        channel=channel,
        channel_chat_id=channel_chat_id,
        extra_data={"files": [f["filename"] for f in parsed_files]},
    )
    db.add(user_msg)
    await db.commit()

    # ── Run agent ─────────────────────────────────────────────────────────
    agent_dict = agent_to_dict(agent)
    run_result = await run_agent(
        agent_config=agent_dict,
        user_message=full_message,
    )

    # ── Persist result ────────────────────────────────────────────────────
    execution.status = "completed" if run_result["success"] else "failed"
    execution.output_data = {"response": run_result["response"]}
    execution.logs = run_result["logs"]
    execution.total_tokens = run_result["tokens"]["total"]
    execution.prompt_tokens = run_result["tokens"]["prompt"]
    execution.completion_tokens = run_result["tokens"]["completion"]
    execution.estimated_cost_usd = run_result["cost_usd"]
    execution.completed_at = datetime.utcnow()
    if not run_result["success"]:
        execution.error = run_result["response"]

    # Update stats
    agent.total_runs = (agent.total_runs or 0) + 1
    agent.total_tokens_used = (agent.total_tokens_used or 0) + run_result["tokens"]["total"]
    agent.total_cost_usd = (agent.total_cost_usd or 0.0) + run_result["cost_usd"]
    agent.status = "idle"
    agent.updated_at = datetime.utcnow()

    # Persist memory
    if agent.memory_enabled and run_result["success"]:
        memory_store = agent.memory_store or {}
        memories = memory_store.get("memories", [])
        mem_entry = f"User asked: {message[:100]}"
        if parsed_files:
            mem_entry += f" [with files: {', '.join(f['filename'] for f in parsed_files)}]"
        mem_entry += f" → I responded: {run_result['response'][:100]}"
        memories.append(mem_entry)
        agent.memory_store = {**memory_store, "memories": memories[-50:]}

    # Save agent response message
    agent_msg = Message(
        execution_id=execution.id,
        sender_id=agent_id,
        sender_name=agent.name,
        sender_type="agent",
        recipient_id=channel_chat_id or "user",
        recipient_name="User",
        content=run_result["response"],
        channel=channel,
        channel_chat_id=channel_chat_id,
        extra_data={
            "tokens": run_result["tokens"],
            "cost": run_result["cost_usd"],
            "files_used": [f["filename"] for f in parsed_files],
        },
    )
    db.add(agent_msg)
    await db.commit()

    await ws_manager.broadcast("agent_run_completed", {
        "agent_id": agent_id,
        "execution_id": execution.id,
        "agent_name": agent.name,
        "response": run_result["response"][:200],
        "tokens": run_result["tokens"],
        "cost_usd": run_result["cost_usd"],
        "files_count": len(parsed_files),
    })

    return {
        "execution_id": execution.id,
        "response": run_result["response"],
        "tokens": run_result["tokens"],
        "cost_usd": run_result["cost_usd"],
        "success": run_result["success"],
        "files_processed": [
            {"name": f["filename"], "type": f["type"], "truncated": f.get("truncated", False)}
            for f in parsed_files
        ],
        "file_errors": file_errors,
    }


@router.get(
    "/tools/available",
    response_model=dict,
    summary="List available tools",
    description="Returns all tools that can be assigned to agents, with descriptions and categories.",
)
async def get_available_tools():
    return {
        "tools": [
            {
                "name": name,
                "description": TOOL_DESCRIPTIONS[name],
                "category": TOOL_CATEGORIES.get(name, "utility"),
            }
            for name in TOOL_REGISTRY
        ]
    }


@router.delete(
    "/{agent_id}/memory",
    summary="Clear agent memory",
    description="Wipes all persistent memories for this agent.",
)
async def clear_agent_memory(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    agent.memory_store = {"memories": []}
    agent.updated_at = datetime.utcnow()
    await db.commit()
    return {"message": "Memory cleared", "agent_id": agent_id}
