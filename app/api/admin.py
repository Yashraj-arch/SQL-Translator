"""Locked-down administrative routes for security monitoring and configuration posture."""

from fastapi import APIRouter, Depends

from app.config import Settings
from app.core.audit_logger import get_recent_security_events
from app.core.security import verify_admin_token
from app.dependencies import get_app_settings

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/security-events")
def list_security_events(
    limit: int = 50,
    _: str = Depends(verify_admin_token),
) -> dict:
    """Return recent logged security events (requires ADMIN_API_TOKEN)."""
    return {"events": get_recent_security_events(limit=limit)}


@router.get("/config-status")
def get_config_status(
    _: str = Depends(verify_admin_token),
    settings: Settings = Depends(get_app_settings),
) -> dict:
    """Return redacted security posture booleans without exposing any secrets."""
    return {
        "app_env": settings.app_env,
        "debug": settings.debug,
        "enforce_https": settings.enforce_https,
        "llm_provider": settings.llm_provider,
        "groq_configured": bool(settings.groq_api_key),
        "anthropic_configured": bool(settings.anthropic_api_key),
        "target_db_configured": bool(settings.target_db_url),
        "allow_client_db_url": settings.allow_client_db_url,
        "rate_limit_requests": settings.rate_limit_requests,
        "rate_limit_window_seconds": settings.rate_limit_window_seconds,
    }
