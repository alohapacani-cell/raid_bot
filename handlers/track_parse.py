"""Parse /track command arguments."""

from __future__ import annotations

import re

from utils.helpers import parse_time_hhmm


def parse_track_args(text: str) -> tuple[str, int, int] | None:
    """
    /track <boss query> HH:MM
    Supports: /track 15 22:00, /track qa 22:00, /track queen 22:00, /track "Queen Ant" 22:00
    """
    raw = (text or "").strip()
    if not raw.lower().startswith("/track"):
        return None
    rest = raw[6:].strip()
    if not rest:
        return None

    for pattern in (
        r'^"([^"]+)"\s+(\d{1,2}:\d{2})\s*$',
        r"^'([^']+)'\s+(\d{1,2}:\d{2})\s*$",
        r"^(.+?)\s+(\d{1,2}:\d{2})\s*$",
    ):
        m = re.match(pattern, rest, re.I)
        if not m:
            continue
        boss_q = m.group(1).strip()
        tp = parse_time_hhmm(m.group(2))
        if boss_q and tp:
            return boss_q, tp[0], tp[1]
    return None
