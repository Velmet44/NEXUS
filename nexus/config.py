from __future__ import annotations

import json
import os
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


USER_CONFIG_DIR = Path.home() / ".nexus"
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.json"
PROJECT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.example.json"
PROJECT_ENV_PATHS = [
    Path.cwd() / ".env",
    Path(__file__).resolve().parent.parent / ".env",
    Path(sys.executable).resolve().parent / ".env" if getattr(sys, "frozen", False) else None,
]


DEFAULT_CONFIG: dict[str, Any] = {
    "hotkeys": {
        "toggle_overlay": "ctrl+space",
        "toggle_focus": "ctrl+f",
        "region_capture": "ctrl+shift+s",
    },
    "llm": {
        "provider_priority": ["groq", "cerebras", "gemini"],
        "text_provider": "groq",
        "vision_provider": "gemini",
        "max_tokens": 1024,
        "temperature": 0.4,
        "system_prompt_append": "",
    },
    "providers": {
        "groq": {
            "base_url": "https://api.groq.com/openai/v1",
            "api_key_env": "GROQ_API_KEY",
            "model": "llama-3.3-70b-versatile",
        },
        "cerebras": {
            "base_url": "https://api.cerebras.ai/v1",
            "api_key_env": "CEREBRAS_API_KEY",
            "model": "llama3.1-8b",
        },
        "gemini": {
            "api_key_env": "GEMINI_API_KEY",
            "model": "gemini-2.5-flash",
        },
    },
    "tts": {
        "enabled": False,
        "voice": "en-US-AriaNeural",
    },
    "pc_control": {
        "enabled": True,
        "disabled_tools": [],
        "allowed_applications": {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "paint": "mspaint.exe",
        },
        "mouse_click_requires_confirmation": True,
        "type_requires_confirmation": True,
    },
    "ui": {
        "opacity": 0.92,
        "glow_width_px": 18,
    },
    "privacy": {
        "log_queries": False,
        "log_tool_calls": True,
    },
}


@dataclass
class AppConfig:
    data: dict[str, Any] = field(default_factory=dict)
    _key_rotation_indexes: dict[str, int] = field(default_factory=dict)
    _key_rotation_lock: threading.Lock = field(default_factory=threading.Lock)

    def get(self, path: str, default: Any = None) -> Any:
        node: Any = self.data
        for part in path.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config() -> AppConfig:
    for env_path in PROJECT_ENV_PATHS:
        if env_path is not None:
            load_dotenv(env_path)
    USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    data = DEFAULT_CONFIG
    path = USER_CONFIG_PATH if USER_CONFIG_PATH.exists() else PROJECT_CONFIG_PATH
    if path.exists():
        with path.open("r", encoding="utf-8") as handle:
            data = _merge(data, json.load(handle))
    return AppConfig(data=data)


def provider_api_key(config: AppConfig, provider: str) -> str | None:
    env_name = config.get(f"providers.{provider}.api_key_env")
    if not env_name:
        return None
    raw_keys = os.getenv(env_name, "")
    keys = [key.strip() for key in raw_keys.split(",") if key.strip()]
    if not keys:
        return None
    with config._key_rotation_lock:
        index = config._key_rotation_indexes.get(provider, 0)
        selected = keys[index % len(keys)]
        config._key_rotation_indexes[provider] = (index + 1) % len(keys)
        return selected


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
