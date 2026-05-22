"""Auto-updating raid panel per chat."""

from __future__ import annotations

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest

from database.panels import PanelsDB
from services.respawn_service import RespawnService
from services.timezone_service import TimezoneService
from utils.formatter import fmt_boss_list, fmt_panel_title
from utils.rate_limit import with_retry
from keyboards.inline import panel_refresh_kb


class PanelService:
    def __init__(
        self,
        bot: Bot,
        panels_db: PanelsDB,
        respawn_service: RespawnService,
        tz: TimezoneService,
    ) -> None:
        self.bot = bot
        self.panels = panels_db
        self.respawns = respawn_service
        self.tz = tz

    def _build_text(self, items: list, user_tz: str | None = None) -> str:
        body = fmt_boss_list(items, user_tz)
        return f"{fmt_panel_title()}\n\n{body}"

    async def create_or_refresh(
        self, chat_id: int, user_tz: str | None = None, force_new: bool = False
    ) -> int | None:
        raw = await self.respawns.get_sorted_list(chat_id)
        items = self.respawns.items_for_display(raw)
        text = self._build_text(items, user_tz)
        panel = await self.panels.get(chat_id)

        if panel and not force_new:
            try:
                await with_retry(
                    lambda: self.bot.edit_message_text(
                        text,
                        chat_id=chat_id,
                        message_id=panel["message_id"],
                        reply_markup=panel_refresh_kb(),
                        parse_mode="HTML",
                    )
                )
                await self.panels.set(
                    chat_id,
                    panel["message_id"],
                    self.tz.to_iso(self.tz.now_moscow()),
                )
                return panel["message_id"]
            except TelegramBadRequest:
                pass

        msg = await with_retry(
            lambda: self.bot.send_message(
                chat_id,
                text,
                reply_markup=panel_refresh_kb(),
                parse_mode="HTML",
            )
        )
        await self.panels.set(
            chat_id, msg.message_id, self.tz.to_iso(self.tz.now_moscow())
        )
        return msg.message_id

    async def refresh_chat(self, chat_id: int, user_tz: str | None = None) -> None:
        """Update panel if exists; no-op otherwise."""
        panel = await self.panels.get(chat_id)
        if not panel:
            return
        try:
            await self.create_or_refresh(chat_id, user_tz)
        except Exception:
            try:
                await self.create_or_refresh(chat_id, user_tz, force_new=True)
            except Exception:
                pass

    async def tick_all(self) -> None:
        for panel in await self.panels.list_all():
            try:
                await self.create_or_refresh(panel["chat_id"])
            except Exception:
                try:
                    await self.create_or_refresh(panel["chat_id"], force_new=True)
                except Exception:
                    pass
