from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional
from app.core.database import get_db
from app.models.message import Message

router = APIRouter()


def msg_to_dict(m: Message) -> dict:
    return {
        "id": m.id,
        "execution_id": m.execution_id,
        "sender_id": m.sender_id,
        "sender_name": m.sender_name,
        "sender_type": m.sender_type,
        "recipient_id": m.recipient_id,
        "recipient_name": m.recipient_name,
        "content": m.content,
        "message_type": m.message_type,
        "channel": m.channel,
        "channel_message_id": m.channel_message_id,
        "channel_chat_id": m.channel_chat_id,
        "metadata": m.extra_data or {},
        "is_read": m.is_read,
        "created_at": m.created_at.isoformat(),
    }


@router.get(
    "",
    response_model=List[dict],
    summary="List messages",
    description="Returns message history across all channels. Filter by channel or execution.",
)
async def list_messages(
    limit: int = Query(100, ge=1, le=500),
    execution_id: Optional[str] = Query(None, description="Filter by execution ID"),
    channel: Optional[str] = Query(None, description="Filter by channel: ui, telegram, internal"),
    sender_type: Optional[str] = Query(None, description="Filter by sender type: user, agent, system"),
    db: AsyncSession = Depends(get_db),
):
    q = select(Message).order_by(desc(Message.created_at)).limit(limit)
    if execution_id:
        q = q.where(Message.execution_id == execution_id)
    if channel:
        q = q.where(Message.channel == channel)
    if sender_type:
        q = q.where(Message.sender_type == sender_type)
    result = await db.execute(q)
    msgs = list(reversed(result.scalars().all()))
    return [msg_to_dict(m) for m in msgs]


@router.get(
    "/execution/{execution_id}",
    response_model=List[dict],
    summary="Get messages for execution",
    description="Returns all inter-agent messages for a specific execution, ordered chronologically.",
)
async def get_execution_messages(execution_id: str, db: AsyncSession = Depends(get_db)):
    q = select(Message).where(Message.execution_id == execution_id).order_by(Message.created_at)
    result = await db.execute(q)
    return [msg_to_dict(m) for m in result.scalars().all()]
