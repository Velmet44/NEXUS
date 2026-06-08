from __future__ import annotations

from PyQt6.QtWidgets import QTextEdit


class ResponseDisplay(QTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setStyleSheet(
            """
            QTextEdit {
                background: rgba(10, 10, 15, 205);
                color: white;
                border: 1px solid rgba(0, 170, 255, 120);
                border-radius: 10px;
                padding: 14px;
                font-family: Segoe UI;
                font-size: 16px;
            }
            """
        )

    def reset(self, text: str = "") -> None:
        self.setPlainText(text)

    def append_delta(self, text: str) -> None:
        cursor = self.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(text)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()
