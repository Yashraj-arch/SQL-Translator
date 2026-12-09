"""Node: synthesize Layer 1 (Explain) or Layer 2 (Diagnose) LLM output."""

import json
from langchain_core.runnables import RunnableConfig

from app.agent.prompts.diagnose_prompt import (
    DIAGNOSE_SYSTEM_PROMPT,
    build_diagnose_user_prompt,
)
from app.agent.prompts.explain_prompt import (
    EXPLAIN_SYSTEM_PROMPT,
    build_explain_user_prompt,
)
from app.agent.state import SQLAgentState
from app.llm.groq_client import get_llm_provider


def generate_explain_output_node(state: SQLAgentState, config: RunnableConfig) -> dict:
    """Generate structured explanation (Layer 1) or live diagnosis (Layer 2)."""
    configurable = config.get("configurable", {})
    llm = configurable.get("llm_provider") or get_llm_provider(configurable.get("settings"))

    patterns_json = json.dumps([p.model_dump() for p in state.get("patterns", [])], indent=2)
    mode = state.get("mode", "explain")

    if mode == "diagnose":
        schema_json = json.dumps(state.get("schema_context", {}), indent=2)
        explain_before = state.get("explain_before")
        explain_json = explain_before.model_dump_json(indent=2) if explain_before else "{}"
        user_prompt = build_diagnose_user_prompt(
            sql=state["sql"],
            dialect=state.get("dialect", "mysql"),
            schema_json=schema_json,
            explain_json=explain_json,
            patterns_json=patterns_json,
        )
        payload = llm.generate_json(DIAGNOSE_SYSTEM_PROMPT, user_prompt)
        return {
            "summary": str(payload.get("diagnosis_summary", "")),
            "bottlenecks": [str(item) for item in payload.get("bottlenecks", [])],
            "index_recommendations": [
                str(item) for item in payload.get("index_recommendations", [])
            ],
        }

    parsed_json = state["parsed"].model_dump_json(indent=2) if state.get("parsed") else "{}"
    user_prompt = build_explain_user_prompt(
        sql=state["sql"],
        dialect=state.get("dialect", "mysql"),
        parsed_json=parsed_json,
        patterns_json=patterns_json,
    )
    payload = llm.generate_json(EXPLAIN_SYSTEM_PROMPT, user_prompt)
    return {
        "summary": str(payload.get("summary", "")),
        "clause_breakdown": list(payload.get("clause_breakdown", [])),
        "logical_execution_order": [
            str(step) for step in payload.get("logical_execution_order", [])
        ],
    }
