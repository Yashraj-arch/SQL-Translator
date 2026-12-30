"""Mode A API endpoint: Hybrid SQL Dialect Translator."""

from fastapi import APIRouter, Depends

from app.agent.nodes.translate_node import translate_with_fallback
from app.core.security import verify_bearer_token
from app.dependencies import get_llm_service
from app.llm.provider import LLMProvider
from app.models.responses import TranslateResponse
from app.models.schemas import TranslateRequest

router = APIRouter(tags=["translate"])


@router.post("/translate", response_model=TranslateResponse)
def translate_query(
    payload: TranslateRequest,
    _: str = Depends(verify_bearer_token),
    llm_provider: LLMProvider = Depends(get_llm_service),
) -> TranslateResponse:
    """Translate SQL between dialects using sqlglot first and LLM fallback if needed."""
    result = translate_with_fallback(
        sql=payload.sql,
        source_dialect=payload.source_dialect,
        target_dialect=payload.target_dialect,
        llm_provider=llm_provider,
        allow_llm_fallback=payload.allow_llm_fallback,
    )
    return TranslateResponse(**result)  # type: ignore[arg-type]
