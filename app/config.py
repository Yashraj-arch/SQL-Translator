"""Application configuration loaded from environment variables with security guardrails."""

from functools import lru_cache
from typing import Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

WEAK_DEFAULT_TOKENS = {
    "",
    "changeme",
    "secret",
    "token",
    "dev-sql-translator-token",
    "dev-token",
    "test-token",
}


class Settings(BaseSettings):
    """Central settings for the SQL Translator backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SQL Translator"
    app_env: Literal["development", "staging", "production"] = "development"
    debug: bool = Field(default=False)
    enforce_https: bool = Field(default=False)

    api_bearer_token: str = Field(default="dev-sql-translator-token")
    admin_api_token: str = Field(default="")

    llm_provider: Literal["groq", "anthropic"] = Field(default="groq")
    groq_api_key: str = Field(default="")
    groq_model: str = Field(default="llama-3.3-70b-versatile")
    groq_temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    anthropic_api_key: str = Field(default="")
    anthropic_model: str = Field(default="claude-3-5-sonnet-latest")

    target_db_url: str = Field(default="")
    db_query_timeout_seconds: int = Field(default=10, ge=1, le=120)
    max_verify_rows: int = Field(default=500, ge=10, le=10000)
    default_query_limit: int = Field(default=100, ge=1, le=1000)
    allow_client_db_url: bool = Field(default=True)
    allow_local_sqlite: bool = Field(default=True)
    allowed_db_hosts: list[str] = Field(default_factory=list)

    rate_limit_requests: int = Field(default=60, ge=1, le=10000)
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    chroma_persist_dir: str = Field(default="./chroma_data")
    redis_url: str = Field(default="redis://localhost:6379/0")
    celery_broker_url: str = Field(default="redis://localhost:6379/0")
    celery_result_backend: str = Field(default="redis://localhost:6379/1")

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    @field_validator("app_env", mode="before")
    @classmethod
    def _normalize_env(cls, value: str) -> str:
        return str(value or "development").strip().lower()

    def validate_runtime_security(self) -> None:
        """Fail fast if insecure configuration is active in production."""
        if self.app_env != "production":
            return
        if self.debug:
            raise ValueError("DEBUG must be false when APP_ENV=production.")
        if (
            self.api_bearer_token.strip().lower() in WEAK_DEFAULT_TOKENS
            or len(self.api_bearer_token) < 24
        ):
            raise ValueError(
                "API_BEARER_TOKEN must be a strong (>=24 char) non-default secret in production."
            )
        if not self.admin_api_token or len(self.admin_api_token) < 24:
            raise ValueError("ADMIN_API_TOKEN must be set (>=24 chars) in production.")
        if self.admin_api_token == self.api_bearer_token:
            raise ValueError("ADMIN_API_TOKEN must be distinct from API_BEARER_TOKEN.")
        if "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS cannot contain wildcard '*' in production.")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
