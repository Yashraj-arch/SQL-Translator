"""Unit tests for AST SQL parsing and dialect translation."""

import pytest

from app.core.exceptions import SQLParseError, UnsafeQueryError
from app.sql.dialect import translate_sql
from app.sql.parser import analyze_sql, ensure_read_only


def test_analyze_select_with_joins_and_cte() -> None:
    sql = """
    WITH active_users AS (
        SELECT id, email FROM users WHERE active = 1
    )
    SELECT u.email, o.total
    FROM active_users u
    INNER JOIN orders o ON o.user_id = u.id
    WHERE o.total > 100
    """
    parsed = analyze_sql(sql, dialect="mysql")
    assert parsed.is_read_only is True
    assert parsed.statement_type == "SELECT"
    assert "active_users" in parsed.ctes
    assert "users" in parsed.tables
    assert "orders" in parsed.tables
    assert "active_users" not in parsed.tables
    assert len(parsed.joins) == 1


def test_rejects_empty_and_multi_statement_sql() -> None:
    with pytest.raises(SQLParseError):
        analyze_sql("   ", dialect="mysql")

    with pytest.raises(SQLParseError):
        analyze_sql("SELECT 1; SELECT 2;", dialect="mysql")


def test_mutating_query_blocked_by_read_only_guard() -> None:
    parsed = analyze_sql("DELETE FROM users WHERE id = 1", dialect="mysql")
    assert parsed.is_read_only is False
    with pytest.raises(UnsafeQueryError):
        ensure_read_only(parsed)


def test_cross_dialect_translation() -> None:
    translated = translate_sql(
        "SELECT IFNULL(name, 'anon') FROM users LIMIT 5",
        source_dialect="mysql",
        target_dialect="postgres",
    )
    assert "COALESCE" in translated.upper()
