from __future__ import annotations

import logging
import threading

from PyQt6.QtCore import QObject

from nexus.config import AppConfig
from nexus.core.event_bus import EventBus


class HotkeyDaemon(QObject):
    def __init__(self, config: AppConfig, bus: EventBus) -> None:
        super().__init__()
        self.config = config
        self.bus = bus
        self.log = logging.getLogger(__name__)
        self._keyboard = None
        self._registered = False

    def start(self) -> None:
        thread = threading.Thread(target=self._register, name="hotkeys", daemon=True)
        thread.start()

    def _register(self) -> None:
        try:
            import keyboard

            self._keyboard = keyboard
            keyboard.add_hotkey(
                self.config.get("hotkeys.toggle_overlay", "ctrl+space"),
                lambda: self.bus.toggle_overlay.emit(),
            )
            keyboard.add_hotkey(
                self.config.get("hotkeys.region_capture", "ctrl+shift+s"),
                lambda: self.bus.start_region_capture.emit(),
            )
            keyboard.add_hotkey(
                self.config.get("hotkeys.toggle_focus", "ctrl+f"),
                lambda: self.bus.toggle_input_focus.emit(),
            )
            self._registered = True
            self.log.info("Global hotkeys registered")
        except Exception:
            self.log.exception("Global hotkey registration failed")

    @property
    def registered(self) -> bool:
        return self._registered
