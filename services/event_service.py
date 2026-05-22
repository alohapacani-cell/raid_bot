"""Event scheduling and lifecycle."""

from __future__ import annotations

from datetime import datetime, timedelta

from database.events import EventsDB
import config
from services.timezone_service import TimezoneService


class EventService:
    def __init__(self, events_db: EventsDB, tz: TimezoneService) -> None:
        self.events = events_db
        self.tz = tz

    async def create(
        self,
        chat_id: int,
        title: str,
        h: int,
        mi: int,
        d: int,
        mo: int,
        y: int,
        user_id: int,
        user_tz: str,
    ) -> int:
        event_dt = self.tz.user_local_to_moscow(d, mo, y, h, mi, user_tz)
        return await self.events.add(
            chat_id, title, self.tz.to_iso(event_dt), user_id
        )

    async def list_chat(self, chat_id: int) -> list[dict]:
        rows = await self.events.list_chat(chat_id)
        result = []
        for r in rows:
            result.append(
                {
                    **r,
                    "event_dt": self.tz.parse_iso(r["event_time"]),
                }
            )
        return result

    async def delete(self, event_id: int, chat_id: int) -> bool:
        return await self.events.delete(event_id, chat_id)

    async def cleanup_past(self) -> int:
        now_iso = self.tz.to_iso(self.tz.now_moscow())
        return await self.events.delete_past(now_iso)

    def pending_notifications(self, event: dict, now: datetime) -> list[int]:
        event_dt = event["event_dt"]
        notified = {
            int(x)
            for x in (event.get("notified") or "").split(",")
            if x.strip().isdigit()
        }
        pending = []
        for offset in config.NOTIFY_OFFSETS_MINUTES:
            if offset in notified:
                continue
            trigger = event_dt - timedelta(minutes=offset)
            if now < trigger:
                continue
            if offset > 0 and (event_dt - now).total_seconds() > offset * 60 + 90:
                continue
            pending.append(offset)
        return pending
