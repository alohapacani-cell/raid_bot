"""Parser layer — OCR/AI ready stub."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class ParseResult:
    boss_name: str | None
    boss_id: str | None
    kill_time: datetime | None
    confidence: float
    raw: dict[str, Any]


class ParserService:
    """Future: screenshot OCR and AI parsing."""

    async def parse_image(self, image_bytes: bytes) -> ParseResult:
        return ParseResult(
            boss_name=None,
            boss_id=None,
            kill_time=None,
            confidence=0.0,
            raw={"status": "not_implemented"},
        )

    async def parse_text(self, text: str) -> ParseResult:
        return ParseResult(
            boss_name=None,
            boss_id=None,
            kill_time=None,
            confidence=0.0,
            raw={"text": text},
        )
