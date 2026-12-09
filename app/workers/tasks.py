"""Asynchronous Celery tasks for heavy SQL analysis and optimization."""

from typing import Any

from app.agent.graph import sql_agent_graph
from app.workers.celery_app import celery_app


@celery_app.task(name="sqltranslator.optimize_query_async")
def optimize_query_async(payload: dict[str, Any]) -> dict[str, Any]:
    """Execute the LangGraph optimization flow asynchronously."""
    result = sql_agent_graph.invoke(
        {
            "mode": "optimize",
            "sql": payload["sql"],
            "dialect": payload.get("dialect", "mysql"),
            "db_url": payload.get("db_url"),
            "verify_equivalence": payload.get("verify_equivalence", False),
            "max_retries": payload.get("max_retries", 2),
        }
    )
    return {
        "rewritten_sql": result.get("rewritten_sql"),
        "verified_valid": result.get("verified_valid", False),
        "estimated_row_reduction_pct": result.get("estimated_row_reduction_pct"),
        "rationale": result.get("rationale", ""),
    }
