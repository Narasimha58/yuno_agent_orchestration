"""
Workflows REST API — CRUD + execute endpoint.
"""
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.models.workflow import Workflow
from app.models.agent import Agent
from app.models.execution import Execution
from app.models.message import Message
from app.agents.workflow_executor import execute_workflow
from app.core.ws_manager import ws_manager

logger = logging.getLogger(__name__)
router = APIRouter()


class WorkflowCreate(BaseModel):
    name: str = Field(..., description="Workflow name", example="Research & Write Pipeline")
    description: str = Field("", description="What this workflow does", example="Researches a topic then writes an article")
    nodes: List[Dict[str, Any]] = Field([], description="List of agent nodes in the workflow")
    edges: List[Dict[str, Any]] = Field([], description="Connections between nodes")
    trigger: str = Field("manual", description="Trigger type: manual, schedule, webhook")
    trigger_config: Dict[str, Any] = Field({}, description="Trigger-specific configuration")


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    nodes: Optional[List[Dict[str, Any]]] = None
    edges: Optional[List[Dict[str, Any]]] = None
    trigger: Optional[str] = None
    trigger_config: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class ExecuteWorkflowRequest(BaseModel):
    input: str = Field(..., description="Initial prompt/task for the workflow", example="Write a comprehensive article about quantum computing")
    context: Dict[str, Any] = Field({}, description="Additional context key-value pairs")
    trigger_source: str = Field("ui", description="Who triggered this run")


def wf_to_dict(wf: Workflow) -> dict:
    return {
        "id": wf.id,
        "name": wf.name,
        "description": wf.description,
        "nodes": wf.nodes or [],
        "edges": wf.edges or [],
        "trigger": wf.trigger,
        "trigger_config": wf.trigger_config or {},
        "is_template": wf.is_template,
        "template_name": wf.template_name,
        "is_active": wf.is_active,
        "total_executions": wf.total_executions,
        "last_executed_at": wf.last_executed_at.isoformat() if wf.last_executed_at else None,
        "created_at": wf.created_at.isoformat(),
        "updated_at": wf.updated_at.isoformat(),
    }


@router.get("", response_model=List[dict], summary="List all workflows")
async def list_workflows(db: AsyncSession = Depends(get_db)):
    """Returns all workflows ordered by creation date."""
    result = await db.execute(select(Workflow).order_by(Workflow.created_at.desc()))
    return [wf_to_dict(w) for w in result.scalars().all()]


@router.post(
    "",
    response_model=dict,
    status_code=201,
    summary="Create workflow",
    description="""
Create a new workflow (empty canvas). Add nodes and edges using the visual builder
or by patching the `nodes` and `edges` arrays.

**Node format:**
```json
{
  "id": "node_1",
  "agent_id": "uuid-of-agent",
  "label": "Researcher",
  "task": "Research the topic thoroughly",
  "position": {"x": 100, "y": 200}
}
```

**Edge format:**
```json
{
  "id": "edge_1",
  "source": "node_1",
  "target": "node_2",
  "label": "Research → Write",
  "condition": ""
}
```

**Conditional edges:** Set `condition` to `contains:keyword` or `not_contains:keyword`
to only traverse an edge if the source agent's output matches.
""",
)
async def create_workflow(payload: WorkflowCreate, db: AsyncSession = Depends(get_db)):
    wf = Workflow(
        name=payload.name,
        description=payload.description,
        nodes=payload.nodes,
        edges=payload.edges,
        trigger=payload.trigger,
        trigger_config=payload.trigger_config,
    )
    db.add(wf)
    await db.commit()
    await db.refresh(wf)
    await ws_manager.broadcast("workflow_created", wf_to_dict(wf))
    return wf_to_dict(wf)


@router.get("/{workflow_id}", response_model=dict, summary="Get workflow by ID")
async def get_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    return wf_to_dict(wf)


@router.patch("/{workflow_id}", response_model=dict, summary="Update workflow")
async def update_workflow(workflow_id: str, payload: WorkflowUpdate, db: AsyncSession = Depends(get_db)):
    """Partial update. Used by the visual builder to save node positions and edges."""
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(wf, k, v)
    wf.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(wf)
    await ws_manager.broadcast("workflow_updated", wf_to_dict(wf))
    return wf_to_dict(wf)


@router.delete("/{workflow_id}", status_code=204, summary="Delete workflow")
async def delete_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    await db.delete(wf)
    await db.commit()


@router.post(
    "/{workflow_id}/execute",
    response_model=dict,
    summary="Execute workflow",
    description="""
Run a multi-agent workflow. The engine:

1. **Topological sort** — determines execution order from node graph
2. **Sequential execution** — each agent receives the outputs of its predecessors
3. **Conditional edges** — edges with `condition: "contains:error"` are skipped if output doesn't match
4. **Real-time events** — streams `node_started`, `node_completed`, `execution_completed` via WebSocket
5. **Persists messages** — all inter-agent messages saved to the messages table

**Response includes:**
- `final_output` — last agent's response
- `total_tokens` / `total_cost_usd` — aggregated across all agents
- `execution_id` — track in Monitor
""",
)
async def execute_workflow_endpoint(
    workflow_id: str,
    payload: ExecuteWorkflowRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    agent_ids = list({n["agent_id"] for n in (wf.nodes or []) if n.get("agent_id")})
    if not agent_ids:
        raise HTTPException(status_code=400, detail="Workflow has no agent nodes. Add agents in the builder first.")

    agents_result = await db.execute(select(Agent).where(Agent.id.in_(agent_ids)))
    agents = {a.id: a for a in agents_result.scalars().all()}

    agents_map = {
        a_id: {
            "id": agent.id, "name": agent.name, "role": agent.role,
            "system_prompt": agent.system_prompt, "model": agent.model,
            "tools": agent.tools or [], "memory_enabled": agent.memory_enabled,
            "memory_store": agent.memory_store or {}, "temperature": agent.temperature,
            "max_tokens_per_run": agent.max_tokens_per_run, "max_iterations": agent.max_iterations,
        }
        for a_id, agent in agents.items()
    }

    execution = Execution(
        workflow_id=workflow_id,
        workflow_name=wf.name,
        status="running",
        trigger="manual",
        trigger_source=payload.trigger_source,
        input_data={"input": payload.input, "context": payload.context},
        started_at=datetime.utcnow(),
    )
    db.add(execution)
    await db.commit()
    await db.refresh(execution)
    execution_id = execution.id

    async def save_message(msg_dict: dict):
        valid_cols = set(Message.__table__.columns.keys())
        msg = Message(**{k: v for k, v in msg_dict.items() if k in valid_cols})
        db.add(msg)
        await db.commit()

    try:
        run_result = await execute_workflow(
            workflow=wf_to_dict(wf),
            agents_map=agents_map,
            initial_input=payload.input,
            execution_id=execution_id,
            on_message=save_message,
        )
        execution.status = "completed" if run_result["success"] else "failed"
        execution.output_data = {"final_output": run_result["final_output"]}
        execution.logs = run_result["logs"]
        execution.total_tokens = run_result["total_tokens"]
        execution.estimated_cost_usd = run_result["total_cost_usd"]
        execution.completed_at = datetime.utcnow()
        wf.total_executions = (wf.total_executions or 0) + 1
        wf.last_executed_at = datetime.utcnow()
        await db.commit()
        return {
            "execution_id": execution_id,
            "status": "completed",
            "final_output": run_result["final_output"],
            "total_tokens": run_result["total_tokens"],
            "total_cost_usd": run_result["total_cost_usd"],
            "nodes_executed": len(run_result.get("node_outputs", {})),
        }
    except Exception as e:
        logger.exception(f"Workflow execution failed: {e}")
        execution.status = "failed"
        execution.error = str(e)
        execution.completed_at = datetime.utcnow()
        await db.commit()
        raise HTTPException(status_code=500, detail=str(e))
