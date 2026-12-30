"""Mode B API endpoint: Adaptive SQL Coach."""

from fastapi import APIRouter, Depends
from sqlalchemy.engine import Engine

from app.agent.nodes.coach_node import run_sql_coach
from app.config import Settings
from app.core.security import verify_bearer_token
from app.dependencies import get_app_settings, get_injected_engine, get_llm_service
from app.llm.provider import LLMProvider
from app.models.responses import CoachResponse
from app.models.schemas import CoachRequest

router = APIRouter(tags=["coach"])


@router.post("/coach", response_model=CoachResponse)
def coach_sql(
    payload: CoachRequest,
    _: str = Depends(verify_bearer_token),
    settings: Settings = Depends(get_app_settings),
    llm_provider: LLMProvider = Depends(get_llm_service),
    engine: Engine | None = Depends(get_injected_engine),
) -> CoachResponse:
    """Explain SQL or answer a SQL question tailored to Beginner or Advanced skill level."""
    result = run_sql_coach(
        prompt_or_sql=payload.prompt_or_sql,
        skill_level=payload.skill_level,
        dialect=payload.dialect,
        llm_provider=llm_provider,
        include_ast=payload.include_ast,
        include_explain=payload.include_explain,
        db_url=payload.db_url,
        settings=settings,
        injected_engine=engine,
    )
    return CoachResponse(**result)  # type: ignore[arg-type]
