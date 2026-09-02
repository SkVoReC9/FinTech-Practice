"""Application logging: stdout + file, levels INFO / WARNING / ERROR."""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

_CONFIGURED = False
LOGGER_NAME = "fintech"

_LEVEL_ALIASES = {
    "INFO": logging.INFO,
    "WARN": logging.WARNING,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
}


def _resolve_level(raw: str | None) -> int:
    if not raw:
        return logging.INFO
    return _LEVEL_ALIASES.get(raw.strip().upper(), logging.INFO)


def log_dir() -> Path:
    return Path(os.getenv("LOG_DIR", "logs"))


def log_file_path() -> Path:
    explicit = os.getenv("LOG_FILE")
    if explicit:
        return Path(explicit)
    return log_dir() / "app.log"


def get_logger(name: str | None = None) -> logging.Logger:
    setup_logging()
    if name:
        return logging.getLogger(f"{LOGGER_NAME}.{name}")
    return logging.getLogger(LOGGER_NAME)


def setup_logging(*, force: bool = False) -> logging.Logger:
    global _CONFIGURED
    root = logging.getLogger(LOGGER_NAME)
    if _CONFIGURED and not force:
        return root

    if force:
        for handler in list(root.handlers):
            root.removeHandler(handler)
            handler.close()

    level = _resolve_level(os.getenv("LOG_LEVEL", "INFO"))
    root.setLevel(level)
    root.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    stream = logging.StreamHandler()
    stream.setLevel(level)
    stream.setFormatter(formatter)
    root.addHandler(stream)

    # Avoid polluting the workspace during pytest.
    if os.getenv("TESTING") != "1" and os.getenv("LOG_TO_FILE", "1") != "0":
        path = log_file_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            path,
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)

    _CONFIGURED = True
    root.info(
        "logging_ready level=%s file=%s",
        logging.getLevelName(level),
        "off" if os.getenv("TESTING") == "1" or os.getenv("LOG_TO_FILE", "1") == "0" else str(log_file_path()),
    )
    return root
