"""Notification dispatch for bosses, waves, and events."""

from __future__ import annotations

from datetime import timedelta

from aiogram import Bot

import config
from database.users import UsersDB
from database.subscriptions import SubscriptionsDB
from database.events import EventsDB
from services.respawn_service import RespawnService
from services.timezone_service import TimezoneService
from services.event_service import EventService
from utils.helpers import dev_skip_notifications
from utils.rate_limit import with_retry


class NotifyService:
    def __init__(
        self,
        bot: Bot,
        users_db: UsersDB,
        subs_db: SubscriptionsDB,
        respawn_service: RespawnService,
        events_db: EventsDB,
        event_service: EventService,
        tz: TimezoneService,
    ) -> None:
        self.bot = bot
        self.users = users_db
        self.subs = subs_db
        self.respawns = respawn_service
        self.events_db = events_db
        self.events = event_service
        self.tz = tz
        self._boss_notified: dict[tuple[int, str], set[int]] = {}

    async def tick(self, chat_id: int) -> None:
        if dev_skip_notifications():
            return
        now = self.tz.now_moscow()
        await self._check_bosses(chat_id, now)
        await self._check_events(chat_id, now)

    async def _check_bosses(self, chat_id: int, now) -> None:
        items = await self.respawns.get_sorted_list(chat_id)
        for item in items:
            nxt = item.get("next_spawn")
            if not nxt:
                continue
            boss_id = item["boss_id"]
            key = (chat_id, boss_id)
            done = self._boss_notified.setdefault(key, set())
            for offset in config.NOTIFY_OFFSETS_MINUTES:
                if offset in done:
                    continue
                trigger = nxt - timedelta(minutes=offset)
                if now < trigger:
                    continue
                if offset > 0 and (nxt - now).total_seconds() > offset * 60 + 90:
                    continue
                await self._notify_boss(chat_id, boss_id, item["name"], nxt, offset)
                done.add(offset)

    async def _notify_boss(
        self, chat_id: int, boss_id: str, name: str, nxt, offset: int
    ) -> None:
        if offset == 0:
            text = f"☠️ Респ {name} ({boss_id}) сейчас!"
        else:
            text = f"🔔 {name} ({boss_id}) через {offset} мин"
        subs = await self.subs.subscribers_for_boss(chat_id, boss_id)
        for uid in subs:
            user = await self.users.get(uid)
            if not user or not user.get("notify_enabled", True):
                continue
            try:
                await with_retry(
                    lambda u=uid, t=text: self.bot.send_message(u, t)
                )
            except Exception:
                pass
        try:
            await with_retry(
                lambda: self.bot.send_message(chat_id, text)
            )
        except Exception:
            pass

    async def _check_events(self, chat_id: int, now) -> None:
        events = await self.events.list_chat(chat_id)
        for ev in events:
            pending = self.events.pending_notifications(ev, now)
            if not pending:
                continue
            notified = set(
                int(x)
                for x in (ev.get("notified") or "").split(",")
                if x.strip().isdigit()
            )
            for offset in pending:
                if offset == 0:
                    msg = f"📅 Ивент «{ev['title']}» начался!"
                else:
                    msg = f"📅 Ивент «{ev['title']}» через {offset} мин"
                try:
                    await with_retry(
                        lambda m=msg: self.bot.send_message(chat_id, m)
                    )
                except Exception:
                    pass
                notified.add(offset)
            await self.events_db.update_notified(
                ev["id"], ",".join(str(x) for x in sorted(notified))
            )
