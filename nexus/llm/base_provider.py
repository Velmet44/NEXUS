from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass


@dataclass
class PromptRequest:
    prompt: str
    image_base64: str | None = None
    image_mime: str = "image/jpeg"


class ProviderError(RuntimeError):
    pass


class BaseProvider(ABC):
    name: str
    supports_vision: bool = False

    @abstractmethod
    def stream(self, request: PromptRequest) -> Iterator[str]:
        raise NotImplementedError
