from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .config import Config

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None  # type: ignore


@dataclass
class LLMClient:
    enabled: bool
    client: Optional[object]

    @classmethod
    def from_config(cls, config: Config) -> "LLMClient":
        # Disable LLM if not requested, no API key, placeholder key, or OpenAI not installed
        if (not config.use_llm or 
            not config.openai_api_key or 
            "your-openai-key" in config.openai_api_key.lower() or
            OpenAI is None):
            return cls(enabled=False, client=None)
        client = OpenAI(api_key=config.openai_api_key)
        return cls(enabled=True, client=client)

    def generate(self, prompt: str, max_tokens: int = 128, temperature: float = 0.8) -> str:
        if not self.enabled or self.client is None:
            # Fallback: simple echo/trim for deterministic runs
            return prompt[:max_tokens]
        # Minimal wrapper around Chat Completions API (model configurable if desired)
        response = self.client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return (response.choices[0].message.content or "").strip()


