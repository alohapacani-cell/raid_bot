"""Boss respawn calculation and listing."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from database.bosses import BossesDB
from database.respawns import RespawnsDB
from services.boss_resolve_service import BossResolveResult, BossResolveService
from services.timezone_service import TimezoneService


class RespawnService:
    def __init__(
        self,
        bosses_db: BossesDB,
        respawns_db: RespawnsDB,
        tz: TimezoneService,
    ) -> None:
        self.bosses = bosses_db
        self.respawns = respawns_db
        self.tz = tz
        self.resolve = BossResolveService(bosses_db)
        self._list_cache: dict[int, tuple[float, list]] = {}

    async def track_kill_at(
        self,
        chat_id: int,
        boss_key: str,
        kill_time: datetime,
        user_id: int,
    ) -> datetime | None:
        boss = await self.bosses.get(boss_key)
        if not boss:
            return None
        hours = float(boss.get("respawn_hours", 6))
        next_spawn = kill_time + timedelta(hours=hours)
        await self.respawns.set_respawn(
            chat_id,
            boss_key,
            self.tz.to_iso(next_spawn),
            user_id,
            self.tz.to_iso(self.tz.now_moscow()),
        )
        self._list_cache.pop(chat_id, None)
        return next_spawn

    async def resolve_boss(self, boss_query: str) -> BossResolveResult:
        return await self.resolve.resolve(boss_query)

    async def track_at_time(
        self,
        chat_id: int,
        boss_query: str,
        h: int,
        mi: int,
        user_id: int,
        user_tz: str,
    ) -> tuple[str, datetime] | BossResolveResult | None:
        resolved = await self.resolve_boss(boss_query)
        if resolved.status in ("ambiguous", "not_found", "empty"):
            return resolved
        boss_key = resolved.boss_id
        assert boss_key
        now = self.tz.now_moscow()
        kill_local = self.tz.user_local_to_moscow(
            now.day, now.month, now.year, h, mi, user_tz
        )
        if kill_local > now:
            kill_local -= timedelta(days=1)
        nxt = await self.track_kill_at(chat_id, boss_key, kill_local, user_id)
        if nxt is None:
            return resolved
        return boss_key, nxt

    def items_for_display(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "boss_id": i["boss_id"],
                "name": i["name"],
                "next_spawn": i.get("next_spawn"),
                "chance": i["chance"],
                "overdue": i.get("overdue", False),
                "category": i.get("category"),
            }
            for i in items
        ]

    async def track_now(self, chat_id: int, boss_key: str, user_id: int) -> datetime | None:
        return await self.track_kill_at(
            chat_id, boss_key, self.tz.now_moscow(), user_id
        )

    async def get_sorted_list(self, chat_id: int) -> list[dict[str, Any]]:
        idx = await self.bosses.get_index()
        bosses = await self.bosses.get_all()
        resp_map = {
            r["boss"]: r for r in await self.respawns.list_chat(chat_id)
        }
        now = self.tz.now_moscow()
        items: list[dict[str, Any]] = []

        for bid in idx.enabled_ids:
            info = bosses.get(bid)
            if not info:
                continue
            next_spawn = None
            overdue = False
            if bid in resp_map and resp_map[bid]["next_spawn"]:
                next_spawn = self.tz.parse_iso(resp_map[bid]["next_spawn"])
                if next_spawn < now:
                    overdue = True
            items.append(
                {
                    "boss_id": bid,
                    "name": info.get("name", bid),
                    "category": info.get("category", "field"),
                    "region": info.get("region", "global"),
                    "chance": info.get("chance", 0),
                    "next_spawn": next_spawn,
                    "overdue": overdue,
                    "has_respawn": next_spawn is not None,
                    "sort_key": next_spawn.timestamp() if next_spawn else float("inf"),
                }
            )

        with_resp = sorted(
            [i for i in items if i["has_respawn"]],
            key=lambda x: (0 if x["overdue"] else 1, x["sort_key"]),
        )
        without = sorted(
            [i for i in items if not i["has_respawn"]],
            key=lambda x: x["boss_id"],
        )
        return with_resp + without
