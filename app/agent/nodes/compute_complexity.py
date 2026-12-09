"""Node: compute AST-based SQL complexity metrics."""

from app.agent.state import SQLAgentState
from app.sql.complexity import compute_complexity_metrics


def compute_complexity_node(state: SQLAgentState) -> dict:
    """Compute cyclomatic-style SQL complexity score for the input query."""
    complexity = compute_complexity_metrics(
        sql=state["sql"],
        dialect=state.get("dialect", "mysql"),
    )
    return {"complexity": complexity}
