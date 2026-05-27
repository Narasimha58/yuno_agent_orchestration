"""
Message model — persists all inter-agent and channel messages.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    execution_id: Mapped[str] = mapped_column(String(36), nullable=True)
    
    # Who sent it
    sender_id: Mapped[str] = mapped_column(String(255), nullable=False)   # agent_id or "user" or "system"
    sender_name: Mapped[str] = mapped_column(String(255), default="")
    sender_type: Mapped[str] = mapped_column(String(50), default="agent")  # agent | user | system | channel
    
    # Who receives it
    recipient_id: Mapped[str] = mapped_column(String(255), nullable=True)
    recipient_name: Mapped[str] = mapped_column(String(255), default="")
    
    content: Mapped[str] = mapped_column(Text, nullable=False)
    message_type: Mapped[str] = mapped_column(String(50), default="text")  # text | tool_call | tool_result | system
    
    # Channel info
    channel: Mapped[str] = mapped_column(String(50), default="internal")  # internal | telegram | slack | whatsapp
    channel_message_id: Mapped[str] = mapped_column(String(255), nullable=True)
    channel_chat_id: Mapped[str] = mapped_column(String(255), nullable=True)
    
    extra_data: Mapped[dict] = mapped_column(JSON, default=dict)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
