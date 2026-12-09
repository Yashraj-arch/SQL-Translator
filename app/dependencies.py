"""FastAPI dependency providers for settings, LLM, and database engine."""

from fastapi import Depends
from sqlalchemy.engine import Engine

from app.config import Settings, get_settings
from app.llm.groq_client import get_llm_provider
from app.llm.provider import LLMProvider


def get_app_settings() -> Settings:
    """Return application settings."""
    return get_settings()


def get_llm_service(settings: Settings = Depends(get_app_settings)) -> LLMProvider:
    """Return configured LLM provider (overridable in tests)."""
    return get_llm_provider(settings=settings)


def get_injected_engine() -> Engine | None:
    """Return optional pre-built SQLAlchemy engine (used for dependency injection in tests)."""
    return None
