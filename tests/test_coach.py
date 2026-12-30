"""Tests for Mode B: Adaptive SQL Coach."""

import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.agent.nodes.coach_node import run_sql_coach
from app.dependencies import get_injected_engine, get_llm_service
from app.llm.provider import LLMProvider
from app.main import app


class FakeCoachLLM(LLMProvider):
    def __init__(self) -> None:
        self.last_system_prompt = ""
        self.last_user_prompt = ""

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        self.last_system_prompt = system_prompt
        self.last_user_prompt = user_prompt
        if "beginner" in system_prompt.lower():
            return json.dumps(
                {
                    "explanation": "A JOIN combines matching rows from two tables step by step.",
                    "key_takeaways": ["INNER JOIN keeps only matching rows."],
                    "example_sql": "SELECT u.name, o.total FROM users u JOIN orders o ON o.user_id = u.id;",
                }
            )
        return json.dumps(
            {
                "explanation": "Join order starts from the selective filtered table; add an index on orders(user_id).",
                "key_takeaways": ["Avoid full table scans on join keys."],
                "example_sql": "CREATE INDEX idx_orders_user_id ON orders(user_id);",
            }
        )


def _create_sqlite_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT)"))
    return engine


def test_coach_beginner_accepts_plain_english_and_skips_explain() -> None:
    llm = FakeCoachLLM()
    engine = _create_sqlite_engine()
    try:
        res = run_sql_coach(
            prompt_or_sql="Explain INNER JOIN vs LEFT JOIN simply",
            skill_level="beginner",
            dialect="mysql",
            llm_provider=llm,
            include_explain=True,
            injected_engine=engine,
        )
        assert res["skill_level"] == "beginner"
        assert res["input_kind"] == "question"
        assert res["explain"] is None
        assert "beginner" in llm.last_system_prompt.lower()
    finally:
        engine.dispose()


def test_coach_advanced_attaches_ast_and_explain_when_requested() -> None:
    llm = FakeCoachLLM()
    engine = _create_sqlite_engine()
    try:
        res = run_sql_coach(
            prompt_or_sql="SELECT id, email FROM users WHERE email = 'a@b.com'",
            skill_level="advanced",
            dialect="sqlite",
            llm_provider=llm,
            include_ast=True,
            include_explain=True,
            injected_engine=engine,
        )
        assert res["skill_level"] == "advanced"
        assert res["input_kind"] == "sql"
        assert res["parsed"] is not None
        assert "users" in res["parsed"].tables
        assert res["explain"] is not None
        assert "Live EXPLAIN Plan" in llm.last_user_prompt
    finally:
        engine.dispose()


def test_coach_endpoint() -> None:
    llm = FakeCoachLLM()
    engine = _create_sqlite_engine()
    app.dependency_overrides[get_llm_service] = lambda: llm
    app.dependency_overrides[get_injected_engine] = lambda: engine
    client = TestClient(app)
    headers = {"Authorization": "Bearer dev-sql-translator-token"}
    try:
        resp = client.post(
            "/coach",
            headers=headers,
            json={
                "prompt_or_sql": "SELECT id FROM users",
                "skill_level": "advanced",
                "dialect": "sqlite",
                "include_explain": True,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["skill_level"] == "advanced"
        assert body["explain"] is not None
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
