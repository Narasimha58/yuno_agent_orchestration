"""
Workflow model — defines how agents are connected into a DAG.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Text, Boolean, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Workflow(Base):
    __tablename__ = "workflows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    
    # Visual graph: nodes and edges for the UI builder
    # nodes: list of {id, agent_id, label, position: {x, y}, type}
    # edges: list of {id, source, target, condition, label}
    nodes: Mapped[list] = mapped_column(JSON, default=list)
    edges: Mapped[list] = mapped_column(JSON, default=list)
    
    # Execution config
    trigger: Mapped[str] = mapped_column(String(50), default="manual")  # manual, schedule, message
    trigger_config: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Template
    is_template: Mapped[bool] = mapped_column(Boolean, default=False)
    template_name: Mapped[str] = mapped_column(String(255), nullable=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Stats
    total_executions: Mapped[int] = mapped_column(default=0)
    last_executed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
