"""Layer 3 API endpoint: SQL rewrite and EXPLAIN verification."""

from fastapi import APIRouter, Depends
from sqlalchemy.engine import Engine

from app.agent.graph import sql_agent_graph
from app.config import Settings
from app.core.security import verify_bearer_token
from app.dependencies import get_app_settings, get_injected_engine, get_llm_service
from app.llm.provider import LLMProvider
from app.models.responses import OptimizeResponse
from app.models.schemas import OptimizeRequest, ResultDiffSummary

router = APIRouter(tags=["optimize"])


@router.post("/optimize", response_model=OptimizeResponse)
def optimize_query(
    payload: OptimizeRequest,
    _: str = Depends(verify_bearer_token),
    settings: Settings = Depends(get_app_settings),
    llm_provider: LLMProvider = Depends(get_llm_service),
    engine: Engine | None = Depends(get_injected_engine),
) -> OptimizeResponse:
    """Rewrite a SQL query and verify it against the live database EXPLAIN plan."""
    result = sql_agent_graph.invoke(
        {
            "mode": "optimize",
            "sql": payload.sql,
            "dialect": payload.dialect,
            "db_url": payload.db_url,
            "verify_equivalence": payload.verify_equivalence,
            "max_retries": payload.max_retries,
        },
        config={
            "configurable": {
                "settings": settings,
                "llm_provider": llm_provider,
                "engine": engine,
            }
        },
    )
    return OptimizeResponse(
        original_sql=payload.sql,
        rewritten_sql=result.get("rewritten_sql", payload.sql),
        parsed_original=result["parsed"],
        parsed_rewritten=result.get("parsed_rewritten"),
        complexity_before=result["complexity"],
        complexity_after=result.get("complexity_after"),
        patterns_found=result.get("patterns", []),
        explain_before=result.get("explain_before"),
        explain_after=result.get("explain_after"),
        estimated_row_reduction_pct=result.get("estimated_row_reduction_pct"),
        verified_valid=result.get("verified_valid", False),
        verification_attempts=result.get("verification_attempts", 0),
        result_diff=result.get("result_diff", ResultDiffSummary()),
        rationale=result.get("rationale", ""),
        changes_made=result.get("changes_made", []),
    )
