"""Bearer and admin token authentication utilities."""

import secrets
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings
from app.core.audit_logger import log_security_event

bearer_scheme = HTTPBearer(auto_error=False)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def verify_bearer_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> str:
    """Validate incoming HTTP Bearer credentials against configured user token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        log_security_event(
            event_type="AUTH_FAILURE",
            client_ip=_client_ip(request),
            path=request.url.path,
            detail="Missing or malformed Bearer header.",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not settings.api_bearer_token or not secrets.compare_digest(
        credentials.credentials, settings.api_bearer_token
    ):
        log_security_event(
            event_type="AUTH_FAILURE",
            client_ip=_client_ip(request),
            path=request.url.path,
            detail="Invalid bearer token presented.",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return credentials.credentials


def verify_admin_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> str:
    """Require a separate configured ADMIN_API_TOKEN for administrative endpoints."""
    if not settings.admin_api_token:
        log_security_event(
            event_type="ADMIN_AUTH_DISABLED",
            client_ip=_client_ip(request),
            path=request.url.path,
            detail="Admin route accessed while ADMIN_API_TOKEN is unset.",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative routes are disabled until ADMIN_API_TOKEN is configured.",
        )

    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not secrets.compare_digest(credentials.credentials, settings.admin_api_token)
    ):
        log_security_event(
            event_type="ADMIN_AUTH_FAILURE",
            client_ip=_client_ip(request),
            path=request.url.path,
            detail="Unauthorized admin route access attempt.",
            severity="HIGH",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )

    return credentials.credentials
