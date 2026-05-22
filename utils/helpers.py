"""Shared helper utilities."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

def parse_time_hhmm(text: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", text.strip())
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if 0 <= h <= 23 and 0 <= mi <= 59:
        return h, mi
    return None


def parse_date_ddmmyyyy(text: str) -> tuple[int, int, int] | None:
    m = re.fullmatch(r"(\d{2})\.(\d{2})\.(\d{4})", text.strip())
    if not m:
        return None
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        datetime(y, mo, d)
        return d, mo, y
    except ValueError:
        return None


def quote_strip(text: str) -> str:
    text = text.strip()
    if (text.startswith('"') and text.endswith('"')) or (
        text.startswith("'") and text.endswith("'")
    ):
        return text[1:-1]
    return text


def safe_callback_parts(data: str, expected: int) -> list[str] | None:
    parts = data.split(":")
    if len(parts) != expected:
        return None
    return parts


def dev_skip_notifications() -> bool:
    if not config.ENABLE_NOTIFICATIONS:
        return True
    return config.DEV_MODE and not config.MVP_MODE
