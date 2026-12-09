"""Result-set equivalence checker between original and rewritten SQL queries."""

from collections import Counter
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import DatabaseConnectionError
from app.models.schemas import ResultDiffSummary
from app.sql.parser import analyze_sql, ensure_read_only


def _normalize_row(row: tuple[Any, ...]) -> tuple[str, ...]:
    """Convert row values into deterministic comparable representations."""
    return tuple("NULL" if val is None else str(val) for val in row)


def compare_query_results(
    engine: Engine,
    original_sql: str,
    rewritten_sql: str,
    dialect: str = "mysql",
    max_rows: int = 500,
) -> ResultDiffSummary:
    """Run original and rewritten read-only queries with a row cap and compare outputs."""
    parsed_orig = analyze_sql(original_sql, dialect=dialect)
    parsed_new = analyze_sql(rewritten_sql, dialect=dialect)
    ensure_read_only(parsed_orig)
    ensure_read_only(parsed_new)

    orig_clean = parsed_orig.normalized_sql.rstrip(";")
    new_clean = parsed_new.normalized_sql.rstrip(";")

    try:
        with engine.connect() as conn:
            orig_res = conn.execute(text(orig_clean)).fetchmany(max_rows + 1)
            new_res = conn.execute(text(new_clean)).fetchmany(max_rows + 1)
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(f"Result equivalence execution failed: {exc}") from exc

    orig_truncated = len(orig_res) > max_rows
    new_truncated = len(new_res) > max_rows
    orig_rows = [_normalize_row(tuple(r)) for r in orig_res[:max_rows]]
    new_rows = [_normalize_row(tuple(r)) for r in new_res[:max_rows]]

    is_equal = Counter(orig_rows) == Counter(new_rows)
    notes = "Exact row multiset match."
    if not is_equal:
        notes = (
            f"Result mismatch detected (original={len(orig_rows)} rows, "
            f"rewritten={len(new_rows)} rows)."
        )
    elif orig_truncated or new_truncated:
        notes = f"Matched within max_rows cap ({max_rows}); full table results were truncated."

    return ResultDiffSummary(
        checked=True,
        is_equivalent=is_equal,
        original_row_count=len(orig_rows),
        rewritten_row_count=len(new_rows),
        notes=notes,
    )
