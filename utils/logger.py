"""Centralized logging setup."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import config


def setup_logging() -> None:
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, config.LOG_LEVEL, logging.INFO)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    root.addHandler(console)

    for name, filename in (
        ("errors", "errors.log"),
        ("actions", "actions.log"),
        ("debug", "debug.log"),
    ):
        handler = RotatingFileHandler(
            config.LOGS_DIR / filename,
            maxBytes=5_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        handler.setFormatter(fmt)
        handler.setLevel(logging.DEBUG if name == "debug" else logging.INFO)
        logging.getLogger(name).addHandler(handler)
        logging.getLogger(name).propagate = False


def log_action(
    user_id: int | None,
    username: str | None,
    command: str,
    old_value: str | None = None,
    new_value: str | None = None,
) -> None:
    logging.getLogger("actions").info(
        "user_id=%s username=%s command=%s old=%s new=%s",
        user_id,
        username,
        command,
        old_value,
        new_value,
    )


def log_error(msg: str, exc: BaseException | None = None) -> None:
    logging.getLogger("errors").error(msg, exc_info=exc)


def debug(msg: str) -> None:
    logging.getLogger("debug").debug(msg)
