"""Node: generate senior-level SQL upgrade and optional dialect translation."""

import json
from langchain_core.runnables import RunnableConfig

from app.agent.prompts.levelup_prompt import (
    LEVELUP_SYSTEM_PROMPT,
    build_levelup_user_prompt,
)
from app.agent.state import SQLAgentState
from app.core.exceptions import SQLParseError
from app.llm.groq_client import get_llm_provider
from app.sql.complexity import compute_complexity_metrics
from app.sql.dialect import translate_sql


def generate_levelup_node(state: SQLAgentState, config: RunnableConfig) -> dict:
    """Produce an upgraded senior-level SQL version, mentor notes, and optional dialect translation."""
    configurable = config.get("configurable", {})
    llm = configurable.get("llm_provider") or get_llm_provider(configurable.get("settings"))

    dialect = state.get("dialect", "mysql")
    complexity_json = state["complexity"].model_dump_json(indent=2) if state.get("complexity") else "{}"
    patterns_json = json.dumps([p.model_dump() for p in state.get("patterns", [])], indent=2)

    user_prompt = build_levelup_user_prompt(
        sql=state["sql"],
        dialect=dialect,
        skill_level=state.get("skill_level", "normal"),
        complexity_json=complexity_json,
        patterns_json=patterns_json,
    )
    payload = llm.generate_json(LEVELUP_SYSTEM_PROMPT, user_prompt)
    upgraded_sql = str(payload.get("upgraded_sql", state["sql"])).strip()

    complexity_after = None
    try:
        complexity_after = compute_complexity_metrics(upgraded_sql, dialect=dialect)
    except SQLParseError:
        complexity_after = None

    target_dialect = state.get("target_dialect")
    translated_sql = None
    if target_dialect and target_dialect != dialect:
        try:
            translated_sql = translate_sql(upgraded_sql, source_dialect=dialect, target_dialect=target_dialect)
        except SQLParseError:
            translated_sql = translate_sql(state["sql"], source_dialect=dialect, target_dialect=target_dialect)

    return {
        "upgraded_sql": upgraded_sql,
        "translated_sql": translated_sql,
        "complexity_after": complexity_after,
        "mentor_notes": str(payload.get("mentor_notes", "")),
        "techniques_introduced": [str(t) for t in payload.get("techniques_introduced", [])],
        "recommended_indexes": [str(idx) for idx in payload.get("recommended_indexes", [])],
    }
