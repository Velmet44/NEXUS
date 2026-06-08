from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from collections.abc import Iterator

from nexus.config import AppConfig, provider_api_key
from nexus.llm.base_provider import BaseProvider, PromptRequest, ProviderError


class MockProvider(BaseProvider):
    name = "mock"
    supports_vision = True

    def stream(self, request: PromptRequest, reason: str | None = None) -> Iterator[str]:
        image_note = " I received an attached image." if request.image_base64 else ""
        if reason:
            text = f"NEXUS is running in local mock mode because live providers failed: {reason}.{image_note}"
        else:
            text = (
                "NEXUS is running in local mock mode because no configured API key is available."
                f"{image_note} Add GROQ_API_KEY, CEREBRAS_API_KEY, or GEMINI_API_KEY to use live LLM streaming."
            )
        for word in text.split(" "):
            yield word + " "


class OpenAICompatibleProvider(BaseProvider):
    supports_vision = False

    def __init__(self, name: str, config: AppConfig) -> None:
        self.name = name
        self.config = config
        self.log = logging.getLogger(f"{__name__}.{name}")

    def stream(self, request: PromptRequest) -> Iterator[str]:
        if request.image_base64:
            raise ProviderError(f"{self.name} does not support vision in this prototype")
        api_key = provider_api_key(self.config, self.name)
        if not api_key:
            raise ProviderError(f"{self.name} API key is not configured")
        base_url = self.config.get(f"providers.{self.name}.base_url")
        model = self.config.get(f"providers.{self.name}.model")
        payload = {
            "model": model,
            "stream": True,
            "temperature": self.config.get("llm.temperature", 0.4),
            "max_tokens": self.config.get("llm.max_tokens", 1024),
            "messages": [
                {"role": "system", "content": _system_prompt(self.config)},
                {"role": "user", "content": request.prompt},
            ],
        }
        req = urllib.request.Request(
            f"{base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                for raw in response:
                    line = raw.decode("utf-8", errors="ignore").strip()
                    if not line.startswith("data: "):
                        continue
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    chunk = json.loads(data)
                    delta = chunk.get("choices", [{}])[0].get("delta", {}).get("content")
                    if delta:
                        yield delta
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderError(f"{self.name} request failed: {exc}") from exc


class GeminiProvider(BaseProvider):
    name = "gemini"
    supports_vision = True

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def stream(self, request: PromptRequest) -> Iterator[str]:
        api_key = provider_api_key(self.config, self.name)
        if not api_key:
            raise ProviderError("Gemini API key is not configured")
        model = self.config.get("providers.gemini.model", "gemini-2.5-flash")
        parts: list[dict[str, object]] = [{"text": f"{_system_prompt(self.config)}\n\nUser: {request.prompt}"}]
        if request.image_base64:
            parts.append(
                {
                    "inline_data": {
                        "mime_type": request.image_mime,
                        "data": request.image_base64,
                    }
                }
            )
        payload = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": self.config.get("llm.temperature", 0.4),
                "maxOutputTokens": self.config.get("llm.max_tokens", 1024),
            },
        }
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:streamGenerateContent?alt=sse&key={api_key}"
        )
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                for raw in response:
                    line = raw.decode("utf-8", errors="ignore").strip()
                    if not line.startswith("data: "):
                        continue
                    chunk = json.loads(line[6:])
                    for candidate in chunk.get("candidates", []):
                        for part in candidate.get("content", {}).get("parts", []):
                            text = part.get("text")
                            if text:
                                yield text
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderError(f"Gemini request failed: {exc}") from exc


def _system_prompt(config: AppConfig) -> str:
    extra = config.get("llm.system_prompt_append", "")
    return (
        "You are NEXUS, a concise Windows overlay assistant. "
        "Do not claim to perform local actions unless a tool result is shown. "
        "Shell commands are disabled in this prototype. "
        f"{extra}"
    ).strip()
