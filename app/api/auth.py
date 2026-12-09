"""Bearer token verification endpoint."""

from fastapi import APIRouter, Depends

from app.core.security import verify_bearer_token
from app.models.responses import AuthVerifyResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/verify", response_model=AuthVerifyResponse)
def verify_auth(token: str = Depends(verify_bearer_token)) -> AuthVerifyResponse:
    """Confirm that the supplied HTTP Bearer token is valid."""
    prefix = f"{token[:4]}..." if len(token) > 4 else "***"
    return AuthVerifyResponse(authenticated=True, token_prefix=prefix)
