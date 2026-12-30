"""Tests for Mode A: Hybrid SQL Dialect Translator."""

import json
import pytest
from fastapi.testclient import TestClient

from app.agent.nodes.translate_node import translate_with_fallback
from app.core.exceptions import SQLParseError
from app.dependencies import get_llm_service
from app.llm.provider import LLMProvider
from app.main import app


class FakeTranslatorLLM(LLMProvider):
    def __init__(self, broken_output: bool = False) -> None:
        self.broken_output = broken_output

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if self.broken_output:
            return json.dumps(
                {
                    "translated_sql": "SELECT FROM WHERE )))",
                    "changes_note": "Broken syntax",
                }
            )
        return json.dumps(
            {
                "translated_sql": "SELECT STRING_AGG(name, ',') FROM users",
                "changes_note": "Converted MySQL GROUP_CONCAT to PostgreSQL STRING_AGG.",
            }
        )


def test_deterministic_sqlglot_translation_without_llm() -> None:
    result = translate_with_fallback(
        sql="SELECT IFNULL(name, 'anon') FROM users LIMIT 5",
        source_dialect="mysql",
        target_dialect="postgres",
        llm_provider=None,
    )
    assert result["engine_used"] == "sqlglot"
    assert result["validated"] is True
    assert "COALESCE" in str(result["translated_sql"]).upper()


def test_llm_fallback_triggered_and_revalidated() -> None:
    # Unparseable/tricky custom syntax triggers fallback, then parse_one validates output
    result = translate_with_fallback(
        sql="SELECT MY_CUSTOM_AGG(name) FROM users",
        source_dialect="mysql",
        target_dialect="postgres",
        llm_provider=FakeTranslatorLLM(broken_output=False),
    )
    assert result["engine_used"] == "llm_fallback"
    assert result["validated"] is True
    assert "STRING_AGG" in str(result["translated_sql"]).upper()


def test_llm_fallback_rejects_invalid_target_syntax() -> None:
    with pytest.raises(SQLParseError):
        translate_with_fallback(
            sql="SELECT MY_CUSTOM_AGG(name) FROM users",
            source_dialect="mysql",
            target_dialect="postgres",
            llm_provider=FakeTranslatorLLM(broken_output=True),
        )


def test_translate_endpoint() -> None:
    app.dependency_overrides[get_llm_service] = lambda: FakeTranslatorLLM()
    client = TestClient(app)
    headers = {"Authorization": "Bearer dev-sql-translator-token"}
    try:
        resp = client.post(
            "/translate",
            headers=headers,
            json={
                "sql": "SELECT IFNULL(email, 'none') FROM users",
                "source_dialect": "mysql",
                "target_dialect": "postgres",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["validated"] is True
        assert body["engine_used"] == "sqlglot"
        assert "COALESCE" in body["translated_sql"].upper()
    finally:
        app.dependency_overrides.clear()
