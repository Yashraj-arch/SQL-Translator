"""Mode A orchestrator: sqlglot.transpile -> parse_one -> LLM fallback -> parse_one."""

from app.agent.prompts.translate_prompt import (
    TRANSLATE_SYSTEM_PROMPT,
    build_translate_user_prompt,
)
from app.core.exceptions import SQLParseError
from app.llm.provider import LLMProvider
from app.sql.dialect import transpile_and_validate, validate_sql_syntax


def translate_with_fallback(
    sql: str,
    source_dialect: str,
    target_dialect: str,
    llm_provider: LLMProvider | None = None,
    allow_llm_fallback: bool = True,
) -> dict[str, object]:
    """Translate SQL deterministically with sqlglot, falling back to LLM + parse_one verification."""
    rule_result = transpile_and_validate(
        sql=sql,
        source_dialect=source_dialect,
        target_dialect=target_dialect,
    )

    if not rule_result.needs_llm_fallback and rule_result.validated:
        return {
            "original_sql": sql,
            "translated_sql": rule_result.translated_sql,
            "source_dialect": rule_result.source_dialect,
            "target_dialect": rule_result.target_dialect,
            "engine_used": "sqlglot",
            "validated": True,
            "changes_note": rule_result.reason,
        }

    if not allow_llm_fallback or llm_provider is None:
        if rule_result.validated:
            return {
                "original_sql": sql,
                "translated_sql": rule_result.translated_sql,
                "source_dialect": rule_result.source_dialect,
                "target_dialect": rule_result.target_dialect,
                "engine_used": "sqlglot",
                "validated": True,
                "changes_note": rule_result.reason,
            }
        raise SQLParseError(f"Dialect translation failed: {rule_result.reason}")

    user_prompt = build_translate_user_prompt(
        sql=sql,
        source_dialect=rule_result.source_dialect,
        target_dialect=rule_result.target_dialect,
        fallback_reason=rule_result.reason,
    )
    payload = llm_provider.generate_json(TRANSLATE_SYSTEM_PROMPT, user_prompt)
    candidate_sql = str(payload.get("translated_sql", "")).strip()
    changes_note = str(payload.get("changes_note", "Translated via LLM fallback.")).strip()

    # Re-validate LLM output using sqlglot.parse_one()
    validated_sql = validate_sql_syntax(candidate_sql, dialect=rule_result.target_dialect)
    return {
        "original_sql": sql,
        "translated_sql": validated_sql,
        "source_dialect": rule_result.source_dialect,
        "target_dialect": rule_result.target_dialect,
        "engine_used": "llm_fallback",
        "validated": True,
        "changes_note": changes_note,
    }
