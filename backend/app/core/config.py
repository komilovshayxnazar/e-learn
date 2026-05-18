from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "Hayotiy Ilm API"
    VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://hayotiy_ilm:hayotiy_ilm_secret@localhost:5432/hayotiy_ilm"
    DATABASE_URL_SYNC: str = "postgresql+psycopg2://hayotiy_ilm:hayotiy_ilm_secret@localhost:5432/hayotiy_ilm"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Celery / RabbitMQ
    CELERY_BROKER_URL: str = "amqp://hayotiy_ilm:hayotiy_ilm_secret@localhost:5672//"

    # JWT
    SECRET_KEY: str = "hayotiy-ilm-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Google Gemini
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"
    GEMINI_MAX_TOKENS: int = 250

    # Rate Limiting
    FREE_TIER_AI_LIMIT: int = 5  # AI chats per hour for free users
    PREMIUM_TIER_AI_LIMIT: int = 100  # per hour

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()