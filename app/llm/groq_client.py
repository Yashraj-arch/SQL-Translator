"""Groq LLM provider and swappable provider factory."""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.config import Settings, get_settings
from app.core.exceptions import LLMProviderError
from app.llm.anthropic_client import AnthropicLLMProvider
from app.llm.provider import LLMProvider


class GroqLLMProvider(LLMProvider):
    """LLMProvider backed by Groq's fast inference API through ChatGroq."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client: ChatGroq | None = None

    def _get_client(self) -> ChatGroq:
        if not self._settings.groq_api_key:
            raise LLMProviderError(
                "GROQ_API_KEY is not configured. Set GROQ_API_KEY in .env to enable LLM generation."
            )
        if self._client is None:
            self._client = ChatGroq(
                api_key=self._settings.groq_api_key,
                model=self._settings.groq_model,
                temperature=self._settings.groq_temperature,
            )
        return self._client

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        """Invoke ChatGroq with system and human messages."""
        client = self._get_client()
        try:
            response = client.invoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]
            )
        except Exception as exc:  # pragma: no cover - network/API failure wrapper
            raise LLMProviderError(f"Groq inference failed: {exc}") from exc

        content = response.content
        if isinstance(content, list):
            return "\n".join(str(part) for part in content)
        return str(content)


def get_llm_provider(settings: Settings | None = None) -> LLMProvider:
    """Factory returning the configured LLM provider (Groq or Anthropic)."""
    cfg = settings or get_settings()
    if cfg.llm_provider == "anthropic":
        return AnthropicLLMProvider(settings=cfg)
    return GroqLLMProvider(settings=cfg)
