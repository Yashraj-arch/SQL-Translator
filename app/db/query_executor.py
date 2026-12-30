"""Bounded read-only SQL query executor for Mode C (Database Assistant)."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import DatabaseConnectionError
from app.db.connection import apply_session_timeout, redact_db_secrets
from app.sql.parser import enforce_select_and_limit


def _serialize_cell(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def execute_read_only_query(
    engine: Engine,
    sql: str,
    dialect: str | None = None,
    timeout_seconds: int = 10,
    default_limit: int = 100,
) -> dict[str, Any]:
    """Enforce SELECT-only + LIMIT, apply session timeout, and return bounded rows."""
    engine_dialect = engine.dialect.name.lower()
    parse_dialect = dialect or ("mysql" if engine_dialect.startswith("mysql") else engine_dialect)
    safe_sql, parsed = enforce_select_and_limit(
        sql=sql,
        dialect=parse_dialect,
        default_limit=default_limit,
    )

    try:
        with engine.connect() as conn:
            apply_session_timeout(conn, timeout_seconds=timeout_seconds)
            result = conn.execute(text(safe_sql.rstrip(";")))
            columns = list(result.keys())
            fetched = result.fetchmany(default_limit + 1)
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(
            f"Query execution failed: {redact_db_secrets(str(exc))}"
        ) from exc

    truncated = len(fetched) > default_limit
    rows = [
        {col: _serialize_cell(val) for col, val in zip(columns, row)}
        for row in fetched[:default_limit]
    ]

    return {
        "executed_sql": safe_sql,
        "parsed": parsed,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "truncated": truncated,
    }
