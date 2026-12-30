"""Mode B orchestrator: Adaptive SQL Coach (Beginner / Advanced + optional EXPLAIN)."""

from sqlalchemy.engine import Engine

from app.agent.prompts.coach_prompt import (
    build_coach_user_prompt,
    select_coach_system_prompt,
)
from app.config import Settings
from app.core.exceptions import SQLMentorError
from app.db.connection import create_db_engine
from app.db.explain_runner import run_explain_plan
from app.llm.provider import LLMProvider
from app.models.schemas import ExplainSummary, ParsedSQLInfo
from app.sql.parser import analyze_sql


def run_sql_coach(
    prompt_or_sql: str,
    skill_level: str,
    dialect: str,
    llm_provider: LLMProvider,
    include_ast: bool = True,
    include_explain: bool = False,
    db_url: str | None = None,
    settings: Settings | None = None,
    injected_engine: Engine | None = None,
) -> dict[str, object]:
    """Coach a user on SQL or a plain-English SQL question tailored to skill_level."""
    normalized_level = "advanced" if skill_level == "advanced" else "beginner"
    system_prompt = select_coach_system_prompt(normalized_level)

    parsed: ParsedSQLInfo | None = None
    input_kind = "question"
    if include_ast:
        try:
            parsed = analyze_sql(prompt_or_sql, dialect=dialect)
            input_kind = "sql"
        except SQLMentorError:
            parsed = None
            input_kind = "question"

    explain_summary: ExplainSummary | None = None
    # EXPLAIN context is only attached for Advanced users when requested & read-only SQL is present
    if normalized_level == "advanced" and include_explain and parsed is not None and parsed.is_read_only:
        if injected_engine is not None:
            explain_summary = run_explain_plan(injected_engine, prompt_or_sql, dialect=dialect)
        elif db_url or (settings and settings.target_db_url):
            engine = create_db_engine(db_url=db_url, settings=settings)
            try:
                explain_summary = run_explain_plan(engine, prompt_or_sql, dialect=dialect)
            finally:
                engine.dispose()

    user_prompt = build_coach_user_prompt(
        prompt_or_sql=prompt_or_sql,
        dialect=dialect,
        input_kind=input_kind,
        parsed_json=parsed.model_dump_json(indent=2) if parsed else "",
        explain_json=explain_summary.model_dump_json(indent=2) if explain_summary else "",
    )

    payload = llm_provider.generate_json(system_prompt, user_prompt)
    return {
        "skill_level": normalized_level,
        "input_kind": input_kind,
        "parsed": parsed,
        "explain": explain_summary,
        "explanation": str(payload.get("explanation", "")),
        "key_takeaways": [str(item) for item in payload.get("key_takeaways", [])],
        "example_sql": str(payload.get("example_sql", "")).strip() or None,
    }
