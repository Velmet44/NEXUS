from __future__ import annotations

import platform
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from nexus.config import load_config
from nexus.core.event_bus import EventBus
from nexus.core.hotkey_daemon import HotkeyDaemon
from nexus.ui.overlay_window import OverlayWindow
from nexus.ui.tray import TrayController
from nexus.utils.logger import setup_logging


def main() -> int:
    setup_logging()
    if platform.system() != "Windows":
        print("NEXUS v1 prototype is Windows-only.")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    config = load_config()
    bus = EventBus()
    overlay = OverlayWindow(config, bus)
    tray = TrayController(app, bus)
    tray.show()
    hotkeys = HotkeyDaemon(config, bus)
    hotkeys.start()
    QTimer.singleShot(
        1500,
        lambda: (
            tray.tray.showMessage(
                "NEXUS",
                "If Ctrl+Space does not work, click the tray icon to open the overlay.",
            )
            if not hotkeys.registered
            else None
        ),
    )
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
