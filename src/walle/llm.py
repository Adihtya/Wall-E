"""LLM providers — Step 11.

Supports any OpenAI-compatible endpoint (OpenAI / Groq / OpenRouter / Ollama)
plus a deterministic MockProvider for tests. Never logs full prompts/responses
that may contain secrets — they pass through redaction first.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from pydantic import BaseModel

from walle.config import get_settings
from walle.redaction import redact


class LLMProvider(Protocol):
    """Async chat completion provider."""

    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> str: ...


@dataclass
class CompletionResult:
    text: str
    provider: str
    model: str | None = None


class OpenAICompatibleProvider:
    """Chat-completions endpoint following the OpenAI schema."""

    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.api_key = api_key or (settings.llm_api_key.get_secret_value() if settings.llm_api_key else None)
        self.model = model or settings.llm_model
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(60.0))

    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> str:
        if not self.api_key:
            raise RuntimeError("WALLE_LLM_API_KEY not set — configure .env or use MockProvider for tests")
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload: dict[str, Any] = {
            "model": self.model or "gpt-4o-mini",
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        resp = await self._client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise RuntimeError(f"unexpected LLM response shape: {redact(str(data))}") from exc

    async def aclose(self) -> None:
        await self._client.aclose()


class MockProvider:
    """Deterministic provider for tests and offline development."""

    def __init__(self, responses: dict[str, str] | None = None, default: str = '{"plan": []}') -> None:
        self.responses = responses or {}
        self.default = default
        self.calls: list[dict[str, Any]] = []

    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> str:
        self.calls.append({"prompt": prompt, "system": system, "temperature": temperature, "max_tokens": max_tokens})
        haystack = ((prompt or "") + "\n" + (system or "")).lower()
        for key, value in self.responses.items():
            if key.lower() in haystack:
                return value
        return self.default


_provider: LLMProvider | None = None


def get_provider() -> LLMProvider:
    global _provider
    if _provider is None:
        settings = get_settings()
        if settings.llm_api_key and settings.llm_api_key.get_secret_value():
            _provider = OpenAICompatibleProvider()
        else:
            _provider = MockProvider(default='{"plan": [], "rationale": "no LLM key configured — demo mode"}')
    return _provider


def set_provider(provider: LLMProvider) -> None:
    global _provider
    _provider = provider


async def complete(
    prompt: str,
    system: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> str:
    return await get_provider().complete(prompt, system, temperature, max_tokens)
