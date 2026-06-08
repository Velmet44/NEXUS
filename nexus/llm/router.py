from __future__ import annotations

import logging
from collections.abc import Iterator

from nexus.config import AppConfig
from nexus.llm.base_provider import PromptRequest, ProviderError
from nexus.llm.providers import GeminiProvider, MockProvider, OpenAICompatibleProvider


class LLMRouter:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.log = logging.getLogger(__name__)
        self.providers = {
            "groq": OpenAICompatibleProvider("groq", config),
            "cerebras": OpenAICompatibleProvider("cerebras", config),
            "gemini": GeminiProvider(config),
            "mock": MockProvider(),
        }

    def stream(self, request: PromptRequest) -> Iterator[str]:
        names = self._provider_order(has_image=bool(request.image_base64))
        failures: list[str] = []
        for name in names:
            provider = self.providers[name]
            if request.image_base64 and not provider.supports_vision:
                continue
            try:
                self.log.info("Routing prompt to %s", name)
                yield from provider.stream(request)
                return
            except ProviderError as exc:
                self.log.warning("Provider %s failed: %s", name, exc)
                failures.append(f"{name}: {exc}")
        if failures:
            self.log.warning("Falling back to mock provider after failures")
            yield from self.providers["mock"].stream(request, "; ".join(failures))
            return
        yield from self.providers["mock"].stream(request)

    def _provider_order(self, has_image: bool) -> list[str]:
        if has_image:
            return [self.config.get("llm.vision_provider", "gemini"), "mock"]
        configured = self.config.get("llm.provider_priority", ["groq", "cerebras", "gemini"])
        return [name for name in configured if name in self.providers] + ["mock"]
