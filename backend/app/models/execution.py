"""
Execution model — a single run of a workflow.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, JSON, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Execution(Base):
    __tablename__ = "executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_id: Mapped[str] = mapped_column(String(36), nullable=True)
    workflow_name: Mapped[str] = mapped_column(String(255), default="")
    
    # Single-agent run or full workflow
    agent_id: Mapped[str] = mapped_column(String(36), nullable=True)
    
    status: Mapped[str] = mapped_column(String(50), default="pending")
    # pending → running → completed | failed | cancelled
    
    trigger: Mapped[str] = mapped_column(String(50), default="manual")
    trigger_source: Mapped[str] = mapped_column(String(100), default="")  # telegram:user_id, ui, schedule
    
    input_data: Mapped[dict] = mapped_column(JSON, default=dict)
    output_data: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Real-time log entries
    logs: Mapped[list] = mapped_column(JSON, default=list)
    
    # Cost tracking
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
