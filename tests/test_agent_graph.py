"""End-to-end tests for the LangGraph workflow and FastAPI endpoints."""

import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.agent.graph import sql_agent_graph
from app.dependencies import get_injected_engine, get_llm_service
from app.llm.provider import LLMProvider
from app.main import app


class FakeSQLMentorLLM(LLMProvider):
    """Deterministic test double simulating Groq responses across all 4 layers."""

    def __init__(self, fail_first_rewrite: bool = False) -> None:
        self.fail_first_rewrite = fail_first_rewrite
        self.rewrite_calls = 0

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if "clause_breakdown" in system_prompt:
            return json.dumps(
                {
                    "summary": "Fetches active users filtered by email.",
                    "clause_breakdown": [
                        {
                            "clause": "SELECT",
                            "sql_snippet": "SELECT id, email",
                            "explanation": "Projects the id and email columns.",
                        }
                    ],
                    "logical_execution_order": ["1. FROM users", "2. WHERE active = 1", "3. SELECT id, email"],
                }
            )
        if "diagnosis_summary" in system_prompt:
            return json.dumps(
                {
                    "diagnosis_summary": "Missing index on orders.user_id triggers full scan.",
                    "bottlenecks": ["Table orders uses full scan."],
                    "index_recommendations": ["CREATE INDEX idx_orders_user_id ON orders(user_id);"],
                }
            )
        if "rewritten_sql" in system_prompt:
            self.rewrite_calls += 1
            if self.fail_first_rewrite and self.rewrite_calls == 1:
                return json.dumps(
                    {
                        "rewritten_sql": "SELECT nonexistent_col FROM users",
                        "rationale": "Broken attempt to test retry loop.",
                        "changes_made": ["Invalid column"],
                    }
                )
            return json.dumps(
                {
                    "rewritten_sql": "SELECT id, email, active FROM users WHERE email = 'alice@example.com'",
                    "rationale": "Replaced wildcard with explicit columns and uses indexed email lookup.",
                    "changes_made": ["Explicit column projection", "SARGable predicate"],
                }
            )
        return json.dumps(
            {
                "upgraded_sql": "WITH filtered_users AS (SELECT id, email FROM users WHERE active = 1) SELECT id, email FROM filtered_users",
                "mentor_notes": "Extracted filtering into a readable CTE.",
                "techniques_introduced": ["Common Table Expression (CTE)"],
                "recommended_indexes": ["CREATE INDEX idx_users_active ON users(active);"],
            }
        )


def _create_test_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as conn:
        conn.execute(
            text("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, active INTEGER NOT NULL)")
        )
        conn.execute(text("CREATE INDEX idx_users_email ON users(email)"))
        conn.execute(text("INSERT INTO users VALUES (1, 'alice@example.com', 1), (2, 'bob@example.com', 0)"))
    return engine


def test_optimize_graph_retries_on_invalid_rewrite() -> None:
    engine = _create_test_engine()
    llm = FakeSQLMentorLLM(fail_first_rewrite=True)
    try:
        result = sql_agent_graph.invoke(
            {
                "mode": "optimize",
                "sql": "SELECT * FROM users WHERE LOWER(email) = 'alice@example.com'",
                "dialect": "sqlite",
                "verify_equivalence": True,
                "max_retries": 2,
            },
            config={"configurable": {"engine": engine, "llm_provider": llm}},
        )
        assert result["verified_valid"] is True
        assert result["verification_attempts"] == 2
        assert result["result_diff"].is_equivalent is True
    finally:
        engine.dispose()


def test_fastapi_endpoints_with_auth_and_overrides() -> None:
    engine = _create_test_engine()
    fake_llm = FakeSQLMentorLLM()

    app.dependency_overrides[get_llm_service] = lambda: fake_llm
    app.dependency_overrides[get_injected_engine] = lambda: engine

    client = TestClient(app)
    headers = {"Authorization": "Bearer dev-sql-translator-token"}

    try:
        assert client.get("/health").status_code == 200
        assert client.get("/auth/verify").status_code == 401
        assert client.get("/auth/verify", headers=headers).status_code == 200

        explain_resp = client.post(
            "/explain",
            headers=headers,
            json={"sql": "SELECT id, email FROM users WHERE active = 1", "dialect": "mysql"},
        )
        assert explain_resp.status_code == 200
        assert explain_resp.json()["summary"] == "Fetches active users filtered by email."

        diagnose_resp = client.post(
            "/diagnose",
            headers=headers,
            json={"sql": "SELECT id, email FROM users WHERE active = 1", "dialect": "sqlite"},
        )
        assert diagnose_resp.status_code == 200
        assert "users" in diagnose_resp.json()["schema_context"]["tables"]

        optimize_resp = client.post(
            "/optimize",
            headers=headers,
            json={
                "sql": "SELECT * FROM users WHERE LOWER(email) = 'alice@example.com'",
                "dialect": "sqlite",
                "verify_equivalence": True,
            },
        )
        assert optimize_resp.status_code == 200
        assert optimize_resp.json()["verified_valid"] is True

        levelup_resp = client.post(
            "/levelup",
            headers=headers,
            json={
                "sql": "SELECT id, email FROM users WHERE active = 1",
                "dialect": "mysql",
                "target_dialect": "postgres",
                "skill_level": "normal",
            },
        )
        assert levelup_resp.status_code == 200
        assert levelup_resp.json()["translated_sql"] is not None
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
