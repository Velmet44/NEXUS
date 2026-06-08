from __future__ import annotations

import json
import logging
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from PyQt6.QtWidgets import QMessageBox

from nexus.config import AppConfig
from nexus.utils.logger import TOOL_LOG_FILE


class ToolExecutor:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.log = logging.getLogger(__name__)

    def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if not self.config.get("pc_control.enabled", True):
            return {"ok": False, "error": "PC control is disabled"}
        disabled = set(self.config.get("pc_control.disabled_tools", []))
        if name in disabled:
            return {"ok": False, "error": f"{name} is disabled"}
        handlers = {
            "read_clipboard": self._read_clipboard,
            "write_clipboard": self._write_clipboard,
            "open_application": self._open_application,
            "click": self._click,
            "type_text": self._type_text,
        }
        if name not in handlers:
            return {"ok": False, "error": f"Unknown or unsupported tool: {name}"}
        result = handlers[name](args)
        self._log_call(name, args, result)
        return result

    def _read_clipboard(self, args: dict[str, Any]) -> dict[str, Any]:
        import pyperclip

        return {"ok": True, "text": pyperclip.paste()}

    def _write_clipboard(self, args: dict[str, Any]) -> dict[str, Any]:
        import pyperclip

        pyperclip.copy(str(args.get("text", "")))
        return {"ok": True}

    def _open_application(self, args: dict[str, Any]) -> dict[str, Any]:
        name = str(args.get("name", "")).strip().lower()
        allowed = self.config.get("pc_control.allowed_applications", {})
        command = allowed.get(name)
        if not command:
            return {"ok": False, "error": f"Application is not allowlisted: {name}"}
        subprocess.Popen([command])
        return {"ok": True, "opened": command}

    def _click(self, args: dict[str, Any]) -> dict[str, Any]:
        if self.config.get("pc_control.mouse_click_requires_confirmation", True):
            if not _confirm("NEXUS tool request", "Allow a mouse click?"):
                return {"ok": False, "error": "User denied mouse click"}
        import pyautogui

        x = args.get("x")
        y = args.get("y")
        if x is not None and y is not None:
            pyautogui.click(int(x), int(y))
        else:
            pyautogui.click()
        return {"ok": True}

    def _type_text(self, args: dict[str, Any]) -> dict[str, Any]:
        text = str(args.get("text", ""))
        if self.config.get("pc_control.type_requires_confirmation", True):
            if not _confirm("NEXUS tool request", f"Allow typing this text?\n\n{text[:500]}"):
                return {"ok": False, "error": "User denied typing"}
        import pyautogui

        pyautogui.write(text, interval=0.02)
        return {"ok": True}

    def _log_call(self, name: str, args: dict[str, Any], result: dict[str, Any]) -> None:
        if not self.config.get("privacy.log_tool_calls", True):
            return
        TOOL_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "tool": name,
            "args": args,
            "result": result,
        }
        with TOOL_LOG_FILE.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")


def _confirm(title: str, message: str) -> bool:
    return (
        QMessageBox.question(None, title, message, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        == QMessageBox.StandardButton.Yes
    )
