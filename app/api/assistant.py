"""Mode C API endpoint: Safe Read-Only Database Assistant (Text-to-SQL)."""

from fastapi import APIRouter, Depends
from sqlalchemy.engine import Engine

from app.agent.nodes.text_to_sql import run_database_assistant
from app.config import Settings
from app.core.security import verify_bearer_token
from app.dependencies import get_app_settings, get_injected_engine, get_llm_service
from app.llm.provider import LLMProvider
from app.models.responses import AssistantResponse
from app.models.schemas import AssistantRequest

router = APIRouter(tags=["assistant"])


@router.post("/assistant", response_model=AssistantResponse)
def database_assistant(
    payload: AssistantRequest,
    _: str = Depends(verify_bearer_token),
    settings: Settings = Depends(get_app_settings),
    llm_provider: LLMProvider = Depends(get_llm_service),
    engine: Engine | None = Depends(get_injected_engine),
) -> AssistantResponse:
    """Convert a plain-English question into a safe SELECT query, execute it, and explain results."""
    effective_limit = min(payload.limit, settings.default_query_limit)
    result = run_database_assistant(
        question=payload.question,
        dialect=payload.dialect,
        llm_provider=llm_provider,
        db_url=payload.db_url,
        max_retries=payload.max_retries,
        default_limit=effective_limit,
        settings=settings,
        injected_engine=engine,
    )
    return AssistantResponse(**result)  # type: ignore[arg-type]
