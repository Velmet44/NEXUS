from __future__ import annotations

from PyQt6.QtCore import QEvent, QThread, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QRegion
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
        self.input_focused = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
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
        self.input_bar.input.installEventFilter(self)
        self.input_bar.installEventFilter(self)
        self.bus.toggle_overlay.connect(self.toggle)
        self.bus.toggle_input_focus.connect(self.toggle_input_focus)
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
            self._focus_input()

    def toggle_input_focus(self) -> None:
        if not self.isVisible():
            self.show()
            self._focus_input()
            return
        if self.input_focused or self.input_bar.input.hasFocus():
            self._unfocus_input()
        else:
            self._focus_input()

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
            self._unfocus_input()
            event.accept()
        elif event.key() == Qt.Key.Key_F and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.toggle_input_focus()
            event.accept()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.input_bar.input and event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Escape:
                self._unfocus_input()
                return True
            if event.key() == Qt.Key.Key_F and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.toggle_input_focus()
                return True
        if event.type() == QEvent.Type.MouseButtonPress:
            if watched in (self.input_bar, self.input_bar.input):
                self._focus_input()
        if watched is self.input_bar.input:
            if event.type() == QEvent.Type.FocusIn:
                self.input_focused = True
            elif event.type() == QEvent.Type.FocusOut:
                self.input_focused = False
        return super().eventFilter(watched, event)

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
        self._focus_input()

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

    def _focus_input(self) -> None:
        self.input_focused = True
        self.clearMask()
        self.response.show()
        self.raise_()
        self.activateWindow()
        for delay in (0, 50, 150):
            QTimer.singleShot(delay, self._apply_input_focus)

    def _unfocus_input(self) -> None:
        self.input_focused = False
        self.input_bar.input.clearFocus()
        self.clearFocus()
        self.response.hide()
        QTimer.singleShot(0, self._mask_to_input_bar)

    def _mask_to_input_bar(self) -> None:
        if self.input_focused or not self.isVisible():
            return
        self.setMask(QRegion(self.input_bar.geometry()))

    def _apply_input_focus(self) -> None:
        if not self.isVisible() or not self.input_focused:
            return
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.FocusReason.OtherFocusReason)
        self.input_bar.input.setFocus(Qt.FocusReason.OtherFocusReason)
        self.input_bar.input.setCursorPosition(len(self.input_bar.input.text()))
