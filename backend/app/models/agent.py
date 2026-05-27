"""
Agent model — stores full agent configuration.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Text, Boolean, DateTime, JSON, Float
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(String(100), default="gpt-4o-mini")
    
    # Personality & behavior
    personality: Mapped[dict] = mapped_column(JSON, default=dict)  # tone, verbosity, etc.
    
    # Tools the agent can use
    tools: Mapped[list] = mapped_column(JSON, default=list)  # ["web_search", "calculator", ...]
    
    # Memory configuration
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    memory_config: Mapped[dict] = mapped_column(JSON, default=dict)
    memory_store: Mapped[dict] = mapped_column(JSON, default=dict)  # persisted memories
    
    # Schedule
    schedule_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    schedule_cron: Mapped[str] = mapped_column(String(100), nullable=True)
    schedule_task: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Guardrails / limits
    max_tokens_per_run: Mapped[int] = mapped_column(default=4000)
    max_iterations: Mapped[int] = mapped_column(default=10)
    temperature: Mapped[float] = mapped_column(Float, default=0.7)
    guardrails: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Channels
    channels: Mapped[list] = mapped_column(JSON, default=list)  # ["telegram", "slack"]
    channel_config: Mapped[dict] = mapped_column(JSON, default=dict)
    
    # Skills / capabilities
    skills: Mapped[list] = mapped_column(JSON, default=list)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(50), default="idle")  # idle, running, error
    
    # Stats
    total_runs: Mapped[int] = mapped_column(default=0)
    total_tokens_used: Mapped[int] = mapped_column(default=0)
    total_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Avatar / display
    avatar_emoji: Mapped[str] = mapped_column(String(10), default="🤖")
    color: Mapped[str] = mapped_column(String(20), default="#6366f1")
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
