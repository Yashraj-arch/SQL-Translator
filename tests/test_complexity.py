"""Unit tests for AST-based SQL complexity scoring."""

from app.sql.complexity import compute_complexity_metrics


def test_simple_query_has_low_complexity() -> None:
    metrics = compute_complexity_metrics("SELECT id, name FROM users WHERE id = 1", dialect="mysql")
    assert metrics.rating == "Low"
    assert metrics.score < 2.5
    assert metrics.join_count == 0
    assert metrics.subquery_count == 0


def test_nested_multi_join_query_scores_higher() -> None:
    complex_sql = """
    WITH recent_orders AS (
        SELECT user_id, SUM(total) AS total_spent
        FROM orders
        WHERE created_at >= '2026-01-01'
        GROUP BY user_id
    )
    SELECT u.id, u.email, r.total_spent,
           ROW_NUMBER() OVER (ORDER BY r.total_spent DESC) AS rnk
    FROM users u
    JOIN recent_orders r ON r.user_id = u.id
    JOIN accounts a ON a.user_id = u.id
    WHERE u.id IN (SELECT user_id FROM subscriptions WHERE status = 'active')
    """
    simple_metrics = compute_complexity_metrics("SELECT id FROM users", dialect="mysql")
    complex_metrics = compute_complexity_metrics(complex_sql, dialect="mysql")

    assert complex_metrics.score > simple_metrics.score
    assert complex_metrics.join_count == 2
    assert complex_metrics.cte_count == 1
    assert complex_metrics.window_function_count == 1
    assert complex_metrics.subquery_count >= 1
