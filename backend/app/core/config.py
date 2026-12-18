from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Enterprise AI Operations Agent"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = Field(default="dev-only-insecure-secret-key-change-me-32bytes")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    DATABASE_URL: str = "sqlite:///./enterprise_ai_ops.db"

    # AI Provider: openai | anthropic | local_fallback
    LLM_PROVIDER: str = "local_fallback"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-latest"
    EMBEDDING_DIMENSION: int = 384

    # RAG Configuration
    RAG_CHUNK_SIZE: int = 600
    RAG_CHUNK_OVERLAP: int = 100
    RAG_MIN_SIMILARITY: float = 0.18
    RAG_TOP_K: int = 5

    # MCP Server
    MCP_SERVER_URL: str = "http://localhost:8001"
    MCP_TOOL_TIMEOUT_SECONDS: int = 10
    MCP_SHARED_SECRET: str = "dev-mcp-internal-secret"

    # Observability (Langfuse)
    LANGFUSE_ENABLED: bool = False
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST: str = "https://cloud.langfuse.com"

    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60

    # Approval expiration
    APPROVAL_EXPIRATION_HOURS: int = 48

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql") or self.DATABASE_URL.startswith("postgres://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
