"""
Lineage 2M Telegram Raid Tracker Bot.
Entry point: python bot.py
"""

from __future__ import annotations

import asyncio
import json
import signal
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError

import config
from context import AppContext
from database.users import UsersDB
from database.bosses import BossesDB
from database.respawns import RespawnsDB
from database.events import EventsDB
from database.panels import PanelsDB
from database.subscriptions import SubscriptionsDB
from database.notify_settings import NotifySettingsDB
from database.chat_settings import ChatSettingsDB
from services.timezone_service import TimezoneService
from services.respawn_service import RespawnService
from services.notify_service import NotifyService
from services.wave_service import WaveService
from services.event_service import EventService
from services.panel_service import PanelService
from services.backup_service import BackupService
from services.parser_service import ParserService
from services.boss_import_service import BossImportService
from database.boss_schema import normalize_document
from handlers import setup_routers
from middleware import ContextMiddleware, RateLimitMiddleware, ErrorMiddleware
from utils.logger import setup_logging, log_error, debug
from utils.rate_limit import RateLimiter


class RaidBotApp:
    def __init__(self) -> None:
        self.bot: Bot | None = None
        self.dp: Dispatcher | None = None
        self.ctx: AppContext | None = None
        self._shutdown = asyncio.Event()
        self._bg_task: asyncio.Task | None = None

    def validate_startup(self) -> None:
        if not config.BOT_TOKEN:
            raise RuntimeError("BOT_TOKEN is missing in .env")
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        bosses = BossesDB()
        bosses._ensure_file()
        with open(config.BOSSes_JSON, encoding="utf-8") as f:
            normalize_document(json.load(f))
        debug("Startup validation OK")

    async def init_db(self) -> AppContext:
        users = UsersDB()
        bosses = BossesDB()
        respawns_db = RespawnsDB()
        events_db = EventsDB()
        panels_db = PanelsDB()
        subs = SubscriptionsDB()
        notify_settings = NotifySettingsDB()
        chat_settings = ChatSettingsDB()

        await users.connect()
        await respawns_db.connect()
        await events_db.connect()
        await panels_db.connect()
        await subs.connect()
        await notify_settings.connect()
        await chat_settings.connect()
        await bosses.load()
        boss_import = BossImportService(bosses)
        if config.BOSS_IMPORT_ON_START:
            result = await boss_import.import_manifest()
            debug(f"BOSS_IMPORT_ON_START: {result}")

        bot = Bot(
            token=config.BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        tz = TimezoneService()
        respawn_service = RespawnService(bosses, respawns_db, tz)
        event_service = EventService(events_db, tz)
        ctx = AppContext(
            bot=bot,
            users=users,
            bosses=bosses,
            respawns_db=respawns_db,
            events_db=events_db,
            panels_db=panels_db,
            subs=subs,
            notify_settings=notify_settings,
            chat_settings=chat_settings,
            tz=tz,
            respawn_service=respawn_service,
            notify_service=NotifyService(
                bot, users, subs, respawn_service, events_db, event_service, tz
            ),
            wave_service=WaveService(respawn_service, bosses, notify_settings, tz),
            event_service=event_service,
            panel_service=PanelService(bot, panels_db, respawn_service, tz),
            backup_service=BackupService(),
            parser_service=ParserService(),
            boss_import=boss_import,
            rate_limiter=RateLimiter(cooldown_sec=0.8),
        )
        return ctx

    async def background_loop(self) -> None:
        assert self.ctx
        while not self._shutdown.is_set():
            try:
                if self.ctx.bosses.reload_if_changed():
                    await self.ctx.bosses.load(force=True)
                chat_ids = set(await self.ctx.respawns_db.list_chat_ids())
                for p in await self.ctx.panels_db.list_all():
                    chat_ids.add(p["chat_id"])
                for chat_id in chat_ids:
                    await self.ctx.notify_service.tick(chat_id)
                await self.ctx.panel_service.tick_all()
                await self.ctx.event_service.cleanup_past()
                await self.ctx.backup_service.maybe_backup()
            except Exception as e:
                log_error("Background loop error", e)
            try:
                await asyncio.wait_for(
                    self._shutdown.wait(),
                    timeout=config.BACKGROUND_INTERVAL_SEC,
                )
            except asyncio.TimeoutError:
                pass

    async def shutdown(self) -> None:
        self._shutdown.set()
        if self._bg_task:
            self._bg_task.cancel()
            try:
                await self._bg_task
            except asyncio.CancelledError:
                pass
        if self.ctx:
            await self.ctx.backup_service.run_backup()
            for db in (
                self.ctx.users,
                self.ctx.respawns_db,
                self.ctx.events_db,
                self.ctx.panels_db,
                self.ctx.subs,
                self.ctx.notify_settings,
                self.ctx.chat_settings,
            ):
                await db.close()
            if self.ctx.bot:
                await self.ctx.bot.session.close()

    async def run(self) -> None:
        setup_logging()
        self.validate_startup()
        self.ctx = await self.init_db()
        self.bot = self.ctx.bot
        self.dp = Dispatcher()
        self.dp.update.middleware(ErrorMiddleware())
        self.dp.update.middleware(ContextMiddleware(self.ctx))
        self.dp.update.middleware(RateLimitMiddleware(self.ctx))
        self.dp.include_router(setup_routers())

        loop = asyncio.get_running_loop()
        for sig in (getattr(signal, "SIGINT", None), getattr(signal, "SIGTERM", None)):
            if sig is None:
                continue
            try:
                loop.add_signal_handler(sig, lambda: asyncio.create_task(self.shutdown()))
            except NotImplementedError:
                pass

        self._bg_task = asyncio.create_task(self.background_loop())
        debug("Bot polling started")
        try:
            for attempt in range(5):
                try:
                    await self.dp.start_polling(self.bot)
                    break
                except TelegramNetworkError as e:
                    if attempt >= 4:
                        raise
                    wait = 5 * (attempt + 1)
                    log_error(
                        f"Telegram network error, retry in {wait}s ({attempt + 1}/5)",
                        e,
                    )
                    await asyncio.sleep(wait)
        finally:
            await self.shutdown()


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass
    try:
        asyncio.run(RaidBotApp().run())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        log_error("Fatal", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
