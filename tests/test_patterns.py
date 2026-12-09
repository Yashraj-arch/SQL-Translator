"""Unit tests for SQL anti-pattern detection."""

from app.sql.patterns.library import detect_sql_patterns


def test_detects_select_star_leading_wildcard_and_non_sargable() -> None:
    sql = """
    SELECT *
    FROM users u
    WHERE LOWER(u.email) = 'a@b.com'
      AND u.name LIKE '%john'
    ORDER BY u.created_at DESC
    """
    patterns = detect_sql_patterns(sql, dialect="mysql")
    ids = {p.pattern_id for p in patterns}

    assert "SELECT_STAR" in ids
    assert "NON_SARGABLE_PREDICATE" in ids
    assert "LEADING_WILDCARD_LIKE" in ids
    assert "ORDER_BY_WITHOUT_LIMIT" in ids


def test_clean_indexed_query_avoids_false_positives() -> None:
    sql = """
    SELECT id, email
    FROM users
    WHERE email = 'a@b.com'
    ORDER BY id DESC
    LIMIT 10
    """
    patterns = detect_sql_patterns(sql, dialect="mysql")
    assert patterns == []


def test_detects_count_star_is_not_flagged_as_select_star() -> None:
    sql = "SELECT COUNT(*) FROM users WHERE active = 1"
    patterns = detect_sql_patterns(sql, dialect="mysql")
    ids = {p.pattern_id for p in patterns}
    assert "SELECT_STAR" not in ids
