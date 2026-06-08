from __future__ import annotations

from PyQt6.QtCore import QThread, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget

from nexus.config import AppConfig
from nexus.core.event_bus import EventBus
from nexus.core.session import SessionState
from nexus.llm.base_provider import PromptRequest
from nexus.llm.router import LLMRouter
from nexus.services.tts_service import TTSService
from nexus.ui.input_bar import InputBar
from nexus.ui.region_selector import RegionSelector
from nexus.ui.response_display import ResponseDisplay


class PromptWorker(QThread):
    delta = pyqtSignal(str)
    done = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, router: LLMRouter, request: PromptRequest) -> None:
        super().__init__()
        self.router = router
        self.request = request

    def run(self) -> None:
        text = ""
        try:
            for delta in self.router.stream(self.request):
                text += delta
                self.delta.emit(delta)
            self.done.emit(text)
        except Exception as exc:
            self.failed.emit(str(exc))


class OverlayWindow(QWidget):
    def __init__(self, config: AppConfig, bus: EventBus) -> None:
        super().__init__()
        self.config = config
        self.bus = bus
        self.session = SessionState()
        self.router = LLMRouter(config)
        self.tts = TTSService(config)
        self.worker: PromptWorker | None = None
        self.region_selector: RegionSelector | None = None
        self.busy = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setGeometry(QApplication.primaryScreen().geometry())

        root = QVBoxLayout(self)
        root.setContentsMargins(80, 90, 80, 60)
        root.addStretch(1)
        self.response = ResponseDisplay()
        self.response.setMinimumHeight(180)
        self.response.setMaximumHeight(360)
        root.addWidget(self.response)
        root.addSpacing(16)
        self.input_bar = InputBar()
        self.input_bar.setFixedHeight(54)
        root.addWidget(self.input_bar)

        self.input_bar.submitted.connect(self.submit_prompt)
        self.input_bar.capture_requested.connect(self.start_region_capture)
        self.input_bar.tts_toggled.connect(self._set_tts_enabled)
        self.bus.toggle_overlay.connect(self.toggle)
        self.bus.start_region_capture.connect(self.start_region_capture)
        self.hide()

    def toggle(self) -> None:
        if self.isVisible():
            self.hide()
            self._cancel_worker()
        else:
            self.show()
            self.raise_()
            self.activateWindow()
            self.input_bar.input.setFocus()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        color = QColor("#FFAA00" if self.busy else "#00AAFF")
        color.setAlpha(150)
        pen = QPen(color, int(self.config.get("ui.glow_width_px", 18)))
        painter.setPen(pen)
        inset = pen.width() // 2
        painter.drawRect(self.rect().adjusted(inset, inset, -inset, -inset))

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self._cancel_worker()
            self.hide()

    def start_region_capture(self) -> None:
        self.hide()
        self.region_selector = RegionSelector()
        self.region_selector.captured.connect(self._on_region_captured)
        self.region_selector.cancelled.connect(self.show)
        self.region_selector.show()

    def _on_region_captured(self, image_base64: str) -> None:
        self.session.attach_image(image_base64)
        self.response.reset("Image attached. Type a prompt and press Enter.")
        self.show()
        self.input_bar.input.setFocus()

    def submit_prompt(self, prompt: str) -> None:
        if self.worker and self.worker.isRunning():
            return
        image, mime = self.session.consume_image()
        self.response.reset("")
        self.busy = True
        self.update()
        request = PromptRequest(prompt=prompt, image_base64=image, image_mime=mime)
        self.worker = PromptWorker(self.router, request)
        self.worker.delta.connect(self.response.append_delta)
        self.worker.done.connect(self._on_done)
        self.worker.failed.connect(self._on_error)
        self.worker.start()

    def _on_done(self, text: str) -> None:
        self.busy = False
        self.update()
        self.session.last_response = text
        if self.input_bar.tts_enabled:
            self.tts.speak_async(text)

    def _on_error(self, error: str) -> None:
        self.busy = False
        self.update()
        self.response.reset(f"Error: {error}")

    def _cancel_worker(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.quit()
            self.worker.wait(1000)

    def _set_tts_enabled(self, enabled: bool) -> None:
        self.config.data.setdefault("tts", {})["enabled"] = enabled
