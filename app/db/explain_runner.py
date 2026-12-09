"""Live EXPLAIN plan runner and cross-dialect plan normalizer."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import DatabaseConnectionError
from app.models.schemas import ExplainPlanRow, ExplainSummary
from app.sql.parser import analyze_sql, ensure_read_only


def _to_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_mysql_rows(raw_rows: list[dict[str, Any]]) -> ExplainSummary:
    plan_rows: list[ExplainPlanRow] = []
    total_rows = 0
    has_full_scan = False
    has_filesort = False
    has_temp = False

    for raw in raw_rows:
        access_type = str(raw.get("type") or "") if raw.get("type") is not None else None
        extra = str(raw.get("Extra") or "") if raw.get("Extra") is not None else None
        est_rows = _to_int(raw.get("rows"))
        if est_rows is not None:
            total_rows += est_rows

        if access_type and access_type.upper() == "ALL":
            has_full_scan = True
        if extra:
            extra_lower = extra.lower()
            if "using filesort" in extra_lower:
                has_filesort = True
            if "using temporary" in extra_lower:
                has_temp = True

        plan_rows.append(
            ExplainPlanRow(
                id=_to_int(raw.get("id")) or raw.get("id"),
                select_type=raw.get("select_type"),
                table=raw.get("table"),
                access_type=access_type,
                possible_keys=raw.get("possible_keys"),
                key=raw.get("key"),
                key_len=str(raw.get("key_len")) if raw.get("key_len") is not None else None,
                ref=raw.get("ref"),
                rows=est_rows,
                filtered=_to_float(raw.get("filtered")),
                extra=extra,
                raw=raw,
            )
        )

    return ExplainSummary(
        dialect="mysql",
        total_estimated_rows=total_rows,
        has_full_table_scan=has_full_scan,
        has_filesort=has_filesort,
        has_temporary_table=has_temp,
        rows=plan_rows,
        raw_output=raw_rows,
    )


def _normalize_sqlite_rows(raw_rows: list[dict[str, Any]]) -> ExplainSummary:
    plan_rows: list[ExplainPlanRow] = []
    has_full_scan = False
    has_temp = False

    for raw in raw_rows:
        detail = str(raw.get("detail") or "")
        detail_upper = detail.upper()
        if "SCAN " in detail_upper and "USING COVERING INDEX" not in detail_upper:
            has_full_scan = True
            access_type = "SCAN"
        elif "SEARCH " in detail_upper:
            access_type = "SEARCH"
        else:
            access_type = "PLAN"

        if "USE TEMP B-TREE" in detail_upper:
            has_temp = True

        plan_rows.append(
            ExplainPlanRow(
                id=_to_int(raw.get("id")),
                access_type=access_type,
                extra=detail,
                raw=raw,
            )
        )

    return ExplainSummary(
        dialect="sqlite",
        total_estimated_rows=0,
        has_full_table_scan=has_full_scan,
        has_filesort=has_temp,
        has_temporary_table=has_temp,
        rows=plan_rows,
        raw_output=raw_rows,
    )


def run_explain_plan(engine: Engine, sql: str, dialect: str | None = None) -> ExplainSummary:
    """Execute EXPLAIN on a read-only SQL query and return a normalized summary."""
    engine_dialect = engine.dialect.name.lower()
    parse_dialect = dialect or ("mysql" if engine_dialect.startswith("mysql") else engine_dialect)
    parsed = analyze_sql(sql, dialect=parse_dialect)
    ensure_read_only(parsed)

    cleaned_sql = parsed.normalized_sql.rstrip(";")
    explain_prefix = "EXPLAIN QUERY PLAN " if engine_dialect == "sqlite" else "EXPLAIN "
    explain_stmt = f"{explain_prefix}{cleaned_sql}"

    try:
        with engine.connect() as conn:
            result = conn.execute(text(explain_stmt))
            raw_rows = [dict(row) for row in result.mappings().all()]
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(f"EXPLAIN execution failed: {exc}") from exc

    if engine_dialect == "sqlite":
        return _normalize_sqlite_rows(raw_rows)
    if engine_dialect.startswith("mysql"):
        return _normalize_mysql_rows(raw_rows)

    return ExplainSummary(
        dialect=engine_dialect,
        rows=[ExplainPlanRow(extra=str(row), raw=row) for row in raw_rows],
        raw_output=raw_rows,
    )
