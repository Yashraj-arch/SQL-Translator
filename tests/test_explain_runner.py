"""Integration tests for schema inspection, EXPLAIN runner, and result diffing on SQLite."""

from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.db.explain_runner import run_explain_plan
from app.db.inspector import fetch_schema_metadata
from app.db.result_diff import compare_query_results


def _build_seeded_sqlite_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, active INTEGER NOT NULL)"
            )
        )
        conn.execute(text("CREATE INDEX idx_users_email ON users(email)"))
        conn.execute(
            text(
                "CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, total REAL NOT NULL)"
            )
        )
        conn.execute(text("INSERT INTO users VALUES (1, 'alice@example.com', 1), (2, 'bob@example.com', 0)"))
        conn.execute(text("INSERT INTO orders VALUES (10, 1, 99.5), (11, 1, 50.0), (12, 2, 20.0)"))
    return engine


def test_schema_inspector_and_explain_runner() -> None:
    engine = _build_seeded_sqlite_engine()
    try:
        schema = fetch_schema_metadata(engine, target_tables=["users"])
        assert "users" in schema["tables"]
        assert "orders" not in schema["tables"]
        assert any(idx["name"] == "idx_users_email" for idx in schema["tables"]["users"]["indexes"])

        scan_plan = run_explain_plan(engine, "SELECT id FROM orders WHERE total > 10", dialect="sqlite")
        assert scan_plan.has_full_table_scan is True

        indexed_plan = run_explain_plan(
            engine, "SELECT id FROM users WHERE email = 'alice@example.com'", dialect="sqlite"
        )
        assert indexed_plan.has_full_table_scan is False
    finally:
        engine.dispose()


def test_result_diff_detects_equivalent_and_divergent_queries() -> None:
    engine = _build_seeded_sqlite_engine()
    try:
        same = compare_query_results(
            engine,
            "SELECT u.id, o.total FROM users u JOIN orders o ON o.user_id = u.id WHERE u.active = 1",
            "SELECT o.user_id, o.total FROM orders o WHERE o.user_id IN (SELECT id FROM users WHERE active = 1)",
            dialect="sqlite",
        )
        assert same.checked is True
        assert same.is_equivalent is True

        different = compare_query_results(
            engine,
            "SELECT id FROM users WHERE active = 1",
            "SELECT id FROM users",
            dialect="sqlite",
        )
        assert different.is_equivalent is False
    finally:
        engine.dispose()
