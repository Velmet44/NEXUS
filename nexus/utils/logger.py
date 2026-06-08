from __future__ import annotations

import logging
from pathlib import Path


APP_DIR = Path.home() / ".nexus"
LOG_FILE = APP_DIR / "nexus.log"
TOOL_LOG_FILE = APP_DIR / "tool_log.jsonl"


def setup_logging() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
