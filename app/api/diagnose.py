"""Layer 2 API endpoint: Live schema + EXPLAIN diagnostics."""

from fastapi import APIRouter, Depends
from sqlalchemy.engine import Engine

from app.agent.graph import sql_agent_graph
from app.config import Settings
from app.core.security import verify_bearer_token
from app.dependencies import get_app_settings, get_injected_engine, get_llm_service
from app.llm.provider import LLMProvider
from app.models.responses import DiagnoseResponse
from app.models.schemas import DiagnoseRequest

router = APIRouter(tags=["diagnose"])


@router.post("/diagnose", response_model=DiagnoseResponse)
def diagnose_query(
    payload: DiagnoseRequest,
    _: str = Depends(verify_bearer_token),
    settings: Settings = Depends(get_app_settings),
    llm_provider: LLMProvider = Depends(get_llm_service),
    engine: Engine | None = Depends(get_injected_engine),
) -> DiagnoseResponse:
    """Run live schema inspection and EXPLAIN diagnostics for a SQL query."""
    result = sql_agent_graph.invoke(
        {
            "mode": "diagnose",
            "sql": payload.sql,
            "dialect": payload.dialect,
            "db_url": payload.db_url,
        },
        config={
            "configurable": {
                "settings": settings,
                "llm_provider": llm_provider,
                "engine": engine,
            }
        },
    )
    return DiagnoseResponse(
        parsed=result["parsed"],
        complexity=result["complexity"],
        patterns=result.get("patterns", []),
        schema_context=result.get("schema_context", {}),
        explain=result["explain_before"],
        diagnosis_summary=result.get("summary", ""),
        bottlenecks=result.get("bottlenecks", []),
        index_recommendations=result.get("index_recommendations", []),
    )
