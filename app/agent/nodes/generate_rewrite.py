"""Node: generate an optimized SQL rewrite grounded in schema and EXPLAIN."""

import json
from langchain_core.runnables import RunnableConfig

from app.agent.prompts.rewrite_prompt import (
    REWRITE_SYSTEM_PROMPT,
    build_rewrite_user_prompt,
)
from app.agent.state import SQLAgentState
from app.llm.groq_client import get_llm_provider


def generate_rewrite_node(state: SQLAgentState, config: RunnableConfig) -> dict:
    """Generate a candidate optimized SQL query using schema, EXPLAIN, and feedback."""
    configurable = config.get("configurable", {})
    llm = configurable.get("llm_provider") or get_llm_provider(configurable.get("settings"))

    schema_json = json.dumps(state.get("schema_context", {}), indent=2)
    explain_before = state.get("explain_before")
    explain_json = explain_before.model_dump_json(indent=2) if explain_before else "{}"
    patterns_json = json.dumps([p.model_dump() for p in state.get("patterns", [])], indent=2)

    user_prompt = build_rewrite_user_prompt(
        sql=state["sql"],
        dialect=state.get("dialect", "mysql"),
        schema_json=schema_json,
        explain_json=explain_json,
        patterns_json=patterns_json,
        feedback=state.get("verification_feedback", ""),
    )
    payload = llm.generate_json(REWRITE_SYSTEM_PROMPT, user_prompt)

    return {
        "rewritten_sql": str(payload.get("rewritten_sql", state["sql"])).strip(),
        "rationale": str(payload.get("rationale", "")),
        "changes_made": [str(item) for item in payload.get("changes_made", [])],
    }
