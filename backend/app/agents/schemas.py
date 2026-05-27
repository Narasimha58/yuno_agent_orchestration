from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class PersonalityConfig(BaseModel):
    tone: str = "professional"          # professional, friendly, concise, creative
    verbosity: str = "balanced"         # brief, balanced, detailed
    language: str = "en"


class MemoryConfig(BaseModel):
    max_memories: int = 50
    memory_window: int = 10             # last N messages to keep in context
    persist_summaries: bool = True


class GuardrailsConfig(BaseModel):
    allow_web_search: bool = True
    max_response_length: int = 2000
    blocked_topics: List[str] = []
    require_confirmation: bool = False


class AgentCreate(BaseModel):
    name: str
    role: str
    system_prompt: str
    model: str = "llama3-8b-8192"
    personality: PersonalityConfig = PersonalityConfig()
    tools: List[str] = []
    memory_enabled: bool = True
    memory_config: MemoryConfig = MemoryConfig()
    schedule_enabled: bool = False
    schedule_cron: Optional[str] = None
    schedule_task: Optional[str] = None
    max_tokens_per_run: int = 4000
    max_iterations: int = 10
    temperature: float = 0.7
    guardrails: GuardrailsConfig = GuardrailsConfig()
    channels: List[str] = []
    channel_config: Dict[str, Any] = {}
    skills: List[str] = []
    avatar_emoji: str = "🤖"
    color: str = "#6366f1"


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    personality: Optional[PersonalityConfig] = None
    tools: Optional[List[str]] = None
    memory_enabled: Optional[bool] = None
    memory_config: Optional[MemoryConfig] = None
    schedule_enabled: Optional[bool] = None
    schedule_cron: Optional[str] = None
    schedule_task: Optional[str] = None
    max_tokens_per_run: Optional[int] = None
    max_iterations: Optional[int] = None
    temperature: Optional[float] = None
    guardrails: Optional[GuardrailsConfig] = None
    channels: Optional[List[str]] = None
    channel_config: Optional[Dict[str, Any]] = None
    skills: Optional[List[str]] = None
    avatar_emoji: Optional[str] = None
    color: Optional[str] = None
    is_active: Optional[bool] = None


class AgentResponse(BaseModel):
    id: str
    name: str
    role: str
    system_prompt: str
    model: str
    personality: Dict[str, Any]
    tools: List[str]
    memory_enabled: bool
    memory_config: Dict[str, Any]
    schedule_enabled: bool
    schedule_cron: Optional[str]
    schedule_task: Optional[str]
    max_tokens_per_run: int
    max_iterations: int
    temperature: float
    guardrails: Dict[str, Any]
    channels: List[str]
    channel_config: Dict[str, Any]
    skills: List[str]
    is_active: bool
    status: str
    total_runs: int
    total_tokens_used: int
    total_cost_usd: float
    avatar_emoji: str
    color: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RunAgentRequest(BaseModel):
    message: str
    context: Dict[str, Any] = {}
    channel: str = "ui"
    channel_chat_id: Optional[str] = None
