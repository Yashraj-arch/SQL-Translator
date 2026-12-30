"""Anthropic Claude LLM provider implementation via HTTPS API."""

import httpx

from app.config import Settings, get_settings
from app.core.exceptions import LLMProviderError
from app.llm.provider import LLMProvider


class AnthropicLLMProvider(LLMProvider):
    """LLMProvider backed by Anthropic's Messages API."""

    API_URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        """Invoke Anthropic Messages API with system and user prompts."""
        if not self._settings.anthropic_api_key:
            raise LLMProviderError(
                "ANTHROPIC_API_KEY is not configured. Set ANTHROPIC_API_KEY in .env to use Claude."
            )

        headers = {
            "x-api-key": self._settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self._settings.anthropic_model,
            "max_tokens": 2048,
            "temperature": self._settings.groq_temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }

        try:
            response = httpx.post(self.API_URL, headers=headers, json=payload, timeout=30.0)
            response.raise_for_status()
            data = response.json()
        except Exception as exc:  # pragma: no cover - network/API failure wrapper
            raise LLMProviderError(f"Anthropic inference failed: {exc}") from exc

        blocks = data.get("content", [])
        text_parts = [b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
        return "\n".join(text_parts).strip()
