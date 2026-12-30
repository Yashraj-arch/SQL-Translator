"""Tests for Mode C: Safe Read-Only Database Assistant (Text-to-SQL)."""

import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.agent.nodes.text_to_sql import run_database_assistant
from app.core.exceptions import UnsafeQueryError
from app.dependencies import get_injected_engine, get_llm_service
from app.llm.provider import LLMProvider
from app.main import app
from app.sql.parser import enforce_select_and_limit


class FakeAssistantLLM(LLMProvider):
    """Deterministic LLM double simulating a failed first query and clean recovery."""

    def __init__(self, trigger_retry: bool = False, emit_drop: bool = False) -> None:
        self.trigger_retry = trigger_retry
        self.emit_drop = emit_drop
        self.sql_calls = 0

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if "plain-English summary" in system_prompt or "plain English" in system_prompt:
            return json.dumps(
                {
                    "answer": "Alice spent 149.50 across 2 orders."
                }
            )

        self.sql_calls += 1
        if self.emit_drop:
            return json.dumps({"sql": "DROP TABLE users", "reasoning": "Unsafe test"})

        if self.trigger_retry and self.sql_calls == 1:
            return json.dumps(
                {
                    "sql": "SELECT u.name, SUM(o.wrong_column) FROM users u JOIN orders o ON o.user_id = u.id",
                    "reasoning": "Bad column to exercise retry loop",
                }
            )

        return json.dumps(
            {
                "sql": (
                    "SELECT u.email, SUM(o.total) AS total_spent "
                    "FROM users u JOIN orders o ON o.user_id = u.id "
                    "GROUP BY u.email ORDER BY total_spent DESC"
                ),
                "reasoning": "Joined users and orders to sum spend per customer.",
            }
        )


def _create_seeded_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL)"))
        conn.execute(
            text("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, total REAL NOT NULL)")
        )
        conn.execute(text("INSERT INTO users VALUES (1, 'alice@example.com'), (2, 'bob@example.com')"))
        conn.execute(text("INSERT INTO orders VALUES (10, 1, 99.5), (11, 1, 50.0), (12, 2, 20.0)"))
    return engine


def test_enforce_select_and_limit_blocks_mutations_and_adds_limit() -> None:
    for bad_sql in (
        "DROP TABLE users",
        "DELETE FROM users WHERE id = 1",
        "UPDATE users SET email = 'x'",
        "INSERT INTO users VALUES (3, 'c@d.com')",
        "SELECT 1; DROP TABLE users;",
    ):
        with pytest.raises((UnsafeQueryError, Exception)):
            enforce_select_and_limit(bad_sql, dialect="mysql", default_limit=50)

    safe_sql, _ = enforce_select_and_limit("SELECT id, email FROM users", dialect="mysql", default_limit=50)
    assert "LIMIT 50" in safe_sql.upper()

    capped_sql, _ = enforce_select_and_limit(
        "SELECT id FROM users LIMIT 99999", dialect="mysql", default_limit=50
    )
    assert "LIMIT 50" in capped_sql.upper()


def test_database_assistant_recovers_from_sql_error_via_retry_loop() -> None:
    engine = _create_seeded_db()
    llm = FakeAssistantLLM(trigger_retry=True)
    try:
        res = run_database_assistant(
            question="Who spent the most?",
            dialect="sqlite",
            llm_provider=llm,
            max_retries=3,
            default_limit=25,
            injected_engine=engine,
        )
        assert res["attempts"] == 2
        assert "LIMIT 25" in str(res["generated_sql"]).upper()
        assert res["row_count"] == 2
        assert res["rows"][0]["email"] == "alice@example.com"
        assert "Alice" in str(res["plain_english_answer"])
    finally:
        engine.dispose()


def test_assistant_blocks_unsafe_llm_sql_and_endpoint_works() -> None:
    engine = _create_seeded_db()
    unsafe_llm = FakeAssistantLLM(emit_drop=True)
    try:
        with pytest.raises(UnsafeQueryError):
            run_database_assistant(
                question="Delete everything",
                dialect="sqlite",
                llm_provider=unsafe_llm,
                max_retries=1,
                injected_engine=engine,
            )

        app.dependency_overrides[get_llm_service] = lambda: FakeAssistantLLM()
        app.dependency_overrides[get_injected_engine] = lambda: engine
        client = TestClient(app)
        headers = {"Authorization": "Bearer dev-sql-translator-token"}
        resp = client.post(
            "/assistant",
            headers=headers,
            json={"question": "Show top customers by spend", "dialect": "sqlite"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["row_count"] == 2
        assert "LIMIT 100" in body["generated_sql"].upper()
        assert body["plain_english_answer"]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
