from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional
from app.core.database import get_db
from app.models.execution import Execution

router = APIRouter()


def exec_to_dict(e: Execution) -> dict:
    return {
        "id": e.id,
        "workflow_id": e.workflow_id,
        "workflow_name": e.workflow_name,
        "agent_id": e.agent_id,
        "status": e.status,
        "trigger": e.trigger,
        "trigger_source": e.trigger_source,
        "input_data": e.input_data or {},
        "output_data": e.output_data or {},
        "error": e.error,
        "logs": e.logs or [],
        "total_tokens": e.total_tokens,
        "prompt_tokens": e.prompt_tokens,
        "completion_tokens": e.completion_tokens,
        "estimated_cost_usd": e.estimated_cost_usd,
        "started_at": e.started_at.isoformat() if e.started_at else None,
        "completed_at": e.completed_at.isoformat() if e.completed_at else None,
        "created_at": e.created_at.isoformat(),
    }


@router.get(
    "",
    response_model=List[dict],
    summary="List executions",
    description="Returns agent and workflow run history. Filter by workflow or agent ID.",
)
async def list_executions(
    limit: int = Query(50, description="Max results to return (1–200)", ge=1, le=200),
    workflow_id: Optional[str] = Query(None, description="Filter by workflow ID"),
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    status: Optional[str] = Query(None, description="Filter by status: running, completed, failed"),
    db: AsyncSession = Depends(get_db),
):
    q = select(Execution).order_by(desc(Execution.created_at)).limit(limit)
    if workflow_id:
        q = q.where(Execution.workflow_id == workflow_id)
    if agent_id:
        q = q.where(Execution.agent_id == agent_id)
    if status:
        q = q.where(Execution.status == status)
    result = await db.execute(q)
    return [exec_to_dict(e) for e in result.scalars().all()]


@router.get(
    "/{execution_id}",
    response_model=dict,
    summary="Get execution by ID",
    description="Returns full execution details including logs, token counts, and output.",
)
async def get_execution(execution_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Execution).where(Execution.id == execution_id))
    e = result.scalar_one_or_none()
    if not e:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")
    return exec_to_dict(e)
