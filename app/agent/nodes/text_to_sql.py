"""Mode C orchestrator: schema inspect -> Text-to-SQL -> safety guard -> timeout execute -> retry -> explain."""

import json
from sqlalchemy.engine import Engine

from app.agent.prompts.assistant_prompt import (
    ANSWER_SYNTHESIS_SYSTEM_PROMPT,
    TEXT_TO_SQL_SYSTEM_PROMPT,
    build_answer_user_prompt,
    build_text_to_sql_user_prompt,
)
from app.config import Settings
from app.core.exceptions import DatabaseConnectionError, SQLMentorError
from app.db.connection import create_db_engine
from app.db.inspector import fetch_schema_metadata
from app.db.query_executor import execute_read_only_query
from app.llm.provider import LLMProvider


def run_database_assistant(
    question: str,
    dialect: str,
    llm_provider: LLMProvider,
    db_url: str | None = None,
    max_retries: int = 3,
    default_limit: int = 100,
    settings: Settings | None = None,
    injected_engine: Engine | None = None,
) -> dict[str, object]:
    """Answer a plain-English question safely against a live database with bounded retries."""
    owns_engine = injected_engine is None
    engine = injected_engine or create_db_engine(db_url=db_url, settings=settings)

    try:
        schema_data = fetch_schema_metadata(engine)
        schema_json = json.dumps(schema_data.get("tables", {}), indent=2)
        schema_tables = list(schema_data.get("tables", {}).keys())
        timeout_seconds = settings.db_query_timeout_seconds if settings else 10

        error_feedback = ""
        attempts = 0
        execution_result = None
        last_error: SQLMentorError | None = None

        max_attempts = max(1, min(int(max_retries), 3))
        for attempt in range(1, max_attempts + 1):
            attempts = attempt
            gen_prompt = build_text_to_sql_user_prompt(
                question=question,
                dialect=dialect,
                schema_json=schema_json,
                error_feedback=error_feedback,
            )
            gen_payload = llm_provider.generate_json(TEXT_TO_SQL_SYSTEM_PROMPT, gen_prompt)
            candidate_sql = str(gen_payload.get("sql", "")).strip()

            try:
                execution_result = execute_read_only_query(
                    engine=engine,
                    sql=candidate_sql,
                    dialect=dialect,
                    timeout_seconds=timeout_seconds,
                    default_limit=default_limit,
                )
                break
            except SQLMentorError as exc:
                last_error = exc
                error_feedback = exc.message

        if execution_result is None:
            raise last_error or DatabaseConnectionError("Database assistant failed to execute a valid query.")

        rows_preview = execution_result["rows"][:50]
        ans_prompt = build_answer_user_prompt(
            question=question,
            executed_sql=execution_result["executed_sql"],
            rows_json=json.dumps(rows_preview, indent=2),
            row_count=execution_result["row_count"],
        )
        ans_payload = llm_provider.generate_json(ANSWER_SYNTHESIS_SYSTEM_PROMPT, ans_prompt)

        return {
            "question": question,
            "generated_sql": execution_result["executed_sql"],
            "columns": execution_result["columns"],
            "rows": execution_result["rows"],
            "row_count": execution_result["row_count"],
            "truncated": execution_result["truncated"],
            "attempts": attempts,
            "schema_tables": schema_tables,
            "plain_english_answer": str(ans_payload.get("answer", "")),
        }
    finally:
        if owns_engine:
            engine.dispose()
