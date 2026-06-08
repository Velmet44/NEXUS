from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget


class InputBar(QWidget):
    submitted = pyqtSignal(str)
    capture_requested = pyqtSignal()
    tts_toggled = pyqtSignal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.tts_enabled = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 6, 10, 6)
        layout.setSpacing(8)
        self.status = QLabel("N")
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ask NEXUS anything...")
        self.capture_button = QPushButton("Capture")
        self.tts_button = QPushButton("TTS off")
        layout.addWidget(self.status)
        layout.addWidget(self.input, 1)
        layout.addWidget(self.capture_button)
        layout.addWidget(self.tts_button)
        self.input.returnPressed.connect(self._submit)
        self.capture_button.clicked.connect(self.capture_requested.emit)
        self.tts_button.clicked.connect(self._toggle_tts)
        self.setStyleSheet(
            """
            QWidget {
                background: rgba(15, 15, 20, 220);
                border: 1px solid rgba(0, 170, 255, 150);
                border-radius: 24px;
            }
            QLabel {
                color: rgba(0, 170, 255, 230);
                border: none;
                font-weight: 700;
                font-size: 15px;
            }
            QLineEdit {
                background: transparent;
                color: #f0f0f0;
                border: none;
                font-family: Segoe UI;
                font-size: 15px;
                padding: 8px;
            }
            QPushButton {
                background: rgba(255,255,255,28);
                color: white;
                border: 1px solid rgba(255,255,255,45);
                border-radius: 14px;
                padding: 6px 10px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: rgba(0,170,255,70);
            }
            """
        )

    def _submit(self) -> None:
        text = self.input.text().strip()
        if text:
            self.input.clear()
            self.submitted.emit(text)

    def _toggle_tts(self) -> None:
        self.tts_enabled = not self.tts_enabled
        self.tts_button.setText("TTS on" if self.tts_enabled else "TTS off")
        self.tts_toggled.emit(self.tts_enabled)
