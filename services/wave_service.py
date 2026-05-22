"""Wave / chain grouping of nearby respawns."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from database.bosses import BossesDB
from database.notify_settings import NotifySettingsDB
from services.respawn_service import RespawnService
from services.timezone_service import TimezoneService


class WaveService:
    def __init__(
        self,
        respawn_service: RespawnService,
        bosses_db: BossesDB,
        settings_db: NotifySettingsDB,
        tz: TimezoneService,
    ) -> None:
        self.respawns = respawn_service
        self.bosses = bosses_db
        self.settings = settings_db
        self.tz = tz
        self._cache: dict[int, tuple[float, dict]] = {}

    async def get_nearest_wave(self, chat_id: int) -> dict[str, Any] | None:
        window = await self.settings.get_wave_minutes(chat_id)
        items = await self.respawns.get_sorted_list(chat_id)
        now = self.tz.now_moscow()
        upcoming = [
            i
            for i in items
            if i.get("next_spawn") and i["next_spawn"] >= now
        ]
        if not upcoming:
            return None

        anchor = upcoming[0]["next_spawn"]
        window_td = timedelta(minutes=window)
        group = [
            i
            for i in upcoming
            if i["next_spawn"] <= anchor + window_td
        ]
        minutes = max(0, int((anchor - now).total_seconds() // 60))
        lines = []
        for g in group:
            lines.append(f"{g['boss_id']} {g['name']}")
        return {
            "minutes": minutes,
            "count": len(group),
            "bosses": lines,
            "window": window,
        }
