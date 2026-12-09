"""Layer 1 API endpoint: Clause-by-clause SQL explanation."""

from fastapi import APIRouter, Depends

from app.agent.graph import sql_agent_graph
from app.config import Settings
from app.core.security import verify_bearer_token
from app.dependencies import get_app_settings, get_llm_service
from app.llm.provider import LLMProvider
from app.models.responses import ClauseBreakdown, ExplainResponse
from app.models.schemas import QueryRequest

router = APIRouter(tags=["explain"])


@router.post("/explain", response_model=ExplainResponse)
def explain_query(
    payload: QueryRequest,
    _: str = Depends(verify_bearer_token),
    settings: Settings = Depends(get_app_settings),
    llm_provider: LLMProvider = Depends(get_llm_service),
) -> ExplainResponse:
    """Explain a SQL query using AST analysis and LLM breakdown."""
    result = sql_agent_graph.invoke(
        {
            "mode": "explain",
            "sql": payload.sql,
            "dialect": payload.dialect,
        },
        config={
            "configurable": {
                "settings": settings,
                "llm_provider": llm_provider,
            }
        },
    )
    breakdown = [ClauseBreakdown(**item) for item in result.get("clause_breakdown", [])]
    return ExplainResponse(
        parsed=result["parsed"],
        complexity=result["complexity"],
        patterns=result.get("patterns", []),
        summary=result.get("summary", ""),
        clause_breakdown=breakdown,
        logical_execution_order=result.get("logical_execution_order", []),
    )
