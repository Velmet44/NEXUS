from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SessionState:
    pending_image_base64: str | None = None
    pending_image_mime: str = "image/jpeg"
    last_response: str = ""

    def attach_image(self, image_base64: str, mime: str = "image/jpeg") -> None:
        self.pending_image_base64 = image_base64
        self.pending_image_mime = mime

    def consume_image(self) -> tuple[str | None, str]:
        image = self.pending_image_base64
        mime = self.pending_image_mime
        self.pending_image_base64 = None
        return image, mime
