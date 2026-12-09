"""Abstract LLM provider contract for swappable model backends."""

from abc import ABC, abstractmethod
import json
import re
from typing import Any


class LLMProvider(ABC):
    """Interface implemented by all LLM backends (Groq, OpenAI, Anthropic, or test doubles)."""

    @abstractmethod
    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a raw text response for the given system and user prompts."""

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Generate a response and parse JSON content, stripping markdown fences if present."""
        raw = self.generate_text(system_prompt=system_prompt, user_prompt=user_prompt)
        return parse_json_payload(raw)


def parse_json_payload(raw_text: str) -> dict[str, Any]:
    """Extract a JSON object from raw LLM text output."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_start = cleaned.find("{")
        brace_end = cleaned.rfind("}")
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            cleaned = cleaned[brace_start : brace_end + 1]

    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("LLM response JSON root must be an object.")
    return data
