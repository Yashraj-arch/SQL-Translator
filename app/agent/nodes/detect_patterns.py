"""Node: detect known SQL anti-patterns from AST."""

from app.agent.state import SQLAgentState
from app.sql.patterns.library import detect_sql_patterns


def detect_patterns_node(state: SQLAgentState) -> dict:
    """Detect SQL anti-patterns and optimization hints."""
    patterns = detect_sql_patterns(
        sql=state["sql"],
        dialect=state.get("dialect", "mysql"),
    )
    return {"patterns": patterns}
