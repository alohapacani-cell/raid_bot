"""Split long Telegram messages safely."""

from __future__ import annotations


def split_message(text: str, limit: int = 3900) -> list[str]:
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    current = ""
    for block in text.split("\n\n"):
        piece = block if not current else f"\n\n{block}"
        if len(current) + len(piece) <= limit:
            current += piece
        else:
            if current:
                chunks.append(current)
            if len(block) > limit:
                for i in range(0, len(block), limit):
                    chunks.append(block[i : i + limit])
                current = ""
            else:
                current = block
    if current:
        chunks.append(current)
    return chunks or [text[:limit]]
