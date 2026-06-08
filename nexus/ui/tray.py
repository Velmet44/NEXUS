from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QColor, QIcon, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from nexus.core.event_bus import EventBus


class TrayController:
    def __init__(self, app: QApplication, bus: EventBus) -> None:
        self.app = app
        self.bus = bus
        self.tray = QSystemTrayIcon(self._icon(), app)
        self.tray.setToolTip("NEXUS")
        menu = QMenu()
        show_action = QAction("Toggle Overlay", menu)
        show_action.triggered.connect(self.bus.toggle_overlay.emit)
        capture_action = QAction("Capture Region", menu)
        capture_action.triggered.connect(self.bus.start_region_capture.emit)
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.app.quit)
        menu.addAction(show_action)
        menu.addAction(capture_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._activated)

    def show(self) -> None:
        self.tray.show()
        self.tray.showMessage("NEXUS", "Running. Press Ctrl+Space to toggle overlay.")

    def _activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.bus.toggle_overlay.emit()

    def _icon(self) -> QIcon:
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        color = QColor("#00AAFF")
        painter = None
        from PyQt6.QtGui import QPainter

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(8, 8, 48, 48)
        painter.setPen(QColor("black"))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "N")
        painter.end()
        return QIcon(pixmap)
