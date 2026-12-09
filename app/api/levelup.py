"""Layer 4 API endpoint: Senior SQL mentorship and dialect translation."""

from fastapi import APIRouter, Depends

from app.agent.graph import sql_agent_graph
from app.config import Settings
from app.core.security import verify_bearer_token
from app.dependencies import get_app_settings, get_llm_service
from app.llm.provider import LLMProvider
from app.models.responses import LevelUpResponse
from app.models.schemas import LevelUpRequest

router = APIRouter(tags=["levelup"])


@router.post("/levelup", response_model=LevelUpResponse)
def levelup_query(
    payload: LevelUpRequest,
    _: str = Depends(verify_bearer_token),
    settings: Settings = Depends(get_app_settings),
    llm_provider: LLMProvider = Depends(get_llm_service),
) -> LevelUpResponse:
    """Elevate a SQL query to senior-level patterns and optionally translate dialects."""
    result = sql_agent_graph.invoke(
        {
            "mode": "levelup",
            "sql": payload.sql,
            "dialect": payload.dialect,
            "target_dialect": payload.target_dialect,
            "skill_level": payload.skill_level,
        },
        config={
            "configurable": {
                "settings": settings,
                "llm_provider": llm_provider,
            }
        },
    )
    return LevelUpResponse(
        original_sql=payload.sql,
        upgraded_sql=result.get("upgraded_sql", payload.sql),
        translated_sql=result.get("translated_sql"),
        target_dialect=payload.target_dialect,
        parsed=result["parsed"],
        complexity_before=result["complexity"],
        complexity_after=result.get("complexity_after"),
        patterns=result.get("patterns", []),
        mentor_notes=result.get("mentor_notes", ""),
        techniques_introduced=result.get("techniques_introduced", []),
        recommended_indexes=result.get("recommended_indexes", []),
    )
