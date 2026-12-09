"""Node: execute EXPLAIN on the original query against the live database."""

from langchain_core.runnables import RunnableConfig

from app.agent.state import SQLAgentState
from app.db.connection import create_db_engine
from app.db.explain_runner import run_explain_plan


def run_explain_node(state: SQLAgentState, config: RunnableConfig) -> dict:
    """Run EXPLAIN on the original SQL query and store normalized plan metrics."""
    configurable = config.get("configurable", {})
    injected_engine = configurable.get("engine")
    settings = configurable.get("settings")
    dialect = state.get("dialect", "mysql")

    if injected_engine is not None:
        explain_summary = run_explain_plan(injected_engine, state["sql"], dialect=dialect)
        return {"explain_before": explain_summary}

    engine = create_db_engine(db_url=state.get("db_url"), settings=settings)
    try:
        explain_summary = run_explain_plan(engine, state["sql"], dialect=dialect)
    finally:
        engine.dispose()

    return {"explain_before": explain_summary}
