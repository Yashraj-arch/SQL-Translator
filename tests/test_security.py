"""Security regression tests for middleware, auth, config guardrails, and DB URL guards."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.exceptions import UnsafeDatabaseURLError
from app.db.connection import redact_db_secrets, validate_db_url
from app.main import create_app


def test_production_config_rejects_weak_defaults() -> None:
    with pytest.raises(ValueError):
        Settings(app_env="production", debug=True).validate_runtime_security()

    with pytest.raises(ValueError):
        Settings(
            app_env="production",
            debug=False,
            api_bearer_token="dev-sql-translator-token",
            admin_api_token="a" * 32,
        ).validate_runtime_security()


def test_security_headers_and_admin_route_lockdown() -> None:
    cfg = Settings(
        app_env="staging",
        api_bearer_token="user-token-strong-enough-123456",
        admin_api_token="admin-token-strong-enough-7890",
        rate_limit_requests=4,
        rate_limit_window_seconds=60,
    )
    secured_app = create_app(cfg)
    client = TestClient(secured_app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.headers["X-Content-Type-Options"] == "nosniff"
    assert health.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in health.headers["Content-Security-Policy"]
    # Docs disabled outside development
    assert client.get("/docs").status_code == 404

    # User token cannot access admin endpoints
    user_headers = {"Authorization": "Bearer user-token-strong-enough-123456"}
    assert client.get("/admin/security-events", headers=user_headers).status_code == 403

    # Admin token can access admin endpoints
    admin_headers = {"Authorization": "Bearer admin-token-strong-enough-7890"}
    admin_resp = client.get("/admin/config-status", headers=admin_headers)
    assert admin_resp.status_code == 200
    assert admin_resp.json()["groq_configured"] is False

    # Rate limit triggers 429 on the 5th non-health request (after /docs, /admin x2, /auth/verify)
    assert client.get("/auth/verify", headers=user_headers).status_code == 200
    rate_limited = client.get("/auth/verify", headers=user_headers)
    assert rate_limited.status_code == 429
    assert rate_limited.json()["error_type"] == "RateLimitExceeded"


def test_https_enforcement_rejects_plain_http() -> None:
    cfg = Settings(
        app_env="staging",
        enforce_https=True,
        api_bearer_token="user-token-strong-enough-123456",
        admin_api_token="admin-token-strong-enough-7890",
    )
    client = TestClient(create_app(cfg))
    resp = client.get(
        "/auth/verify",
        headers={"Authorization": "Bearer user-token-strong-enough-123456"},
    )
    assert resp.status_code == 403
    assert resp.json()["error_type"] == "HTTPSRequired"

    https_resp = client.get(
        "/auth/verify",
        headers={
            "Authorization": "Bearer user-token-strong-enough-123456",
            "X-Forwarded-Proto": "https",
        },
    )
    assert https_resp.status_code == 200


def test_db_url_ssrf_and_secret_redaction() -> None:
    cfg = Settings(allow_client_db_url=True, allow_local_sqlite=False)
    with pytest.raises(UnsafeDatabaseURLError):
        validate_db_url("mysql+pymysql://u:p@169.254.169.254:3306/db", cfg, is_client_override=True)
    with pytest.raises(UnsafeDatabaseURLError):
        validate_db_url("sqlite:///./local.db", cfg, is_client_override=True)

    redacted = redact_db_secrets("Error connecting mysql+pymysql://admin:SuperSecret123@db.internal:3306/app")
    assert "SuperSecret123" not in redacted
    assert ":***@db.internal" in redacted
