"""Node: inspect live database schema for referenced tables."""

from langchain_core.runnables import RunnableConfig

from app.agent.state import SQLAgentState
from app.db.connection import create_db_engine
from app.db.inspector import fetch_schema_metadata


def fetch_schema_node(state: SQLAgentState, config: RunnableConfig) -> dict:
    """Pull columns, primary keys, indexes, and foreign keys from the target DB."""
    configurable = config.get("configurable", {})
    injected_engine = configurable.get("engine")
    settings = configurable.get("settings")
    target_tables = state["parsed"].tables if state.get("parsed") else None

    if injected_engine is not None:
        schema_context = fetch_schema_metadata(injected_engine, target_tables=target_tables)
        return {"schema_context": schema_context}

    engine = create_db_engine(db_url=state.get("db_url"), settings=settings)
    try:
        schema_context = fetch_schema_metadata(engine, target_tables=target_tables)
    finally:
        engine.dispose()

    return {"schema_context": schema_context}
