from __future__ import annotations

import asyncio
import logging
import subprocess
import tempfile
import threading
from pathlib import Path

from nexus.config import AppConfig


class TTSService:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.log = logging.getLogger(__name__)

    def speak_async(self, text: str) -> None:
        if not self.config.get("tts.enabled", False) or not text.strip():
            return
        thread = threading.Thread(target=self._speak, args=(text,), name="tts", daemon=True)
        thread.start()

    def _speak(self, text: str) -> None:
        if self._try_edge_tts(text):
            return
        self._try_pyttsx3(text)

    def _try_edge_tts(self, text: str) -> bool:
        try:
            import edge_tts
            import playsound

            async def run() -> Path:
                voice = self.config.get("tts.voice", "en-US-AriaNeural")
                communicate = edge_tts.Communicate(text, voice)
                output = Path(tempfile.gettempdir()) / "nexus_tts.mp3"
                await communicate.save(str(output))
                return output

            output = asyncio.run(run())
            playsound.playsound(str(output), block=True)
            return True
        except Exception:
            self.log.exception("edge-tts failed")
            return False

    def _try_pyttsx3(self, text: str) -> bool:
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception:
            self.log.exception("pyttsx3 failed")
            try:
                subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-Command",
                        "Add-Type -AssemblyName System.Speech; "
                        "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                        f"$s.Speak({text!r})",
                    ],
                    check=False,
                    timeout=30,
                )
                return True
            except Exception:
                self.log.exception("Windows SAPI fallback failed")
                return False
