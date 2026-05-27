from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Yuno AI Platform"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./yuno_ai.db"

    # Groq LLM (primary)
    GROQ_API_KEY: Optional[str] = None
    DEFAULT_MODEL: str = "llama3-8b-8192"

    # OpenAI (optional fallback)
    OPENAI_API_KEY: Optional[str] = None

    # Telegram
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_WEBHOOK_URL: Optional[str] = None

    # Slack (optional)
    SLACK_BOT_TOKEN: Optional[str] = None
    SLACK_APP_TOKEN: Optional[str] = None

    # Security
    SECRET_KEY: str = "change-me-in-production-please"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
