"""Node: parse SQL into AST metadata."""

from app.agent.state import SQLAgentState
from app.sql.parser import analyze_sql


def parse_query_node(state: SQLAgentState) -> dict:
    """Parse raw SQL and populate AST metadata in agent state."""
    parsed = analyze_sql(sql=state["sql"], dialect=state.get("dialect", "mysql"))
    return {
        "parsed": parsed,
        "dialect": parsed.dialect,
    }
