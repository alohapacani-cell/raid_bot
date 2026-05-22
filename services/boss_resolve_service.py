"""Resolve boss query: exact id/alias/name or single partial match."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from database.bosses import BossesDB

ResolveStatus = Literal["exact", "partial", "ambiguous", "not_found", "empty"]


@dataclass
class BossResolveResult:
    boss_id: str | None
    alternatives: list[str]
    status: ResolveStatus
    query: str


class BossResolveService:
    def __init__(self, bosses_db: BossesDB) -> None:
        self.bosses = bosses_db

    async def resolve(self, query: str, max_alternatives: int = 8) -> BossResolveResult:
        q = (query or "").strip()
        if not q:
            return BossResolveResult(None, [], "empty", q)

        exact = await self.bosses.resolve_key(q)
        if exact:
            return BossResolveResult(exact, [], "exact", q)

        hits = await self.bosses.search(q, limit=max_alternatives + 1)
        if len(hits) == 1:
            return BossResolveResult(hits[0], [], "partial", q)
        if len(hits) > 1:
            return BossResolveResult(None, hits[:max_alternatives], "ambiguous", q)
        return BossResolveResult(None, [], "not_found", q)

    async def format_alternatives(self, ids: list[str]) -> str:
        lines = []
        for bid in ids:
            boss = await self.bosses.get(bid)
            name = boss["name"] if boss else "?"
            lines.append(f"• {bid} — {name}")
        return "\n".join(lines)
