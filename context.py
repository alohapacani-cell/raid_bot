"""Shared application context for handlers and background tasks."""

from __future__ import annotations

from dataclasses import dataclass

from aiogram import Bot

from database.users import UsersDB
from database.bosses import BossesDB
from database.respawns import RespawnsDB
from database.events import EventsDB
from database.panels import PanelsDB
from database.subscriptions import SubscriptionsDB
from database.notify_settings import NotifySettingsDB
from database.chat_settings import ChatSettingsDB
from services.respawn_service import RespawnService
from services.notify_service import NotifyService
from services.wave_service import WaveService
from services.event_service import EventService
from services.panel_service import PanelService
from services.backup_service import BackupService
from services.parser_service import ParserService
from services.boss_import_service import BossImportService
from services.timezone_service import TimezoneService
from utils.rate_limit import RateLimiter


@dataclass
class AppContext:
    bot: Bot
    users: UsersDB
    bosses: BossesDB
    respawns_db: RespawnsDB
    events_db: EventsDB
    panels_db: PanelsDB
    subs: SubscriptionsDB
    notify_settings: NotifySettingsDB
    chat_settings: ChatSettingsDB
    tz: TimezoneService
    respawn_service: RespawnService
    notify_service: NotifyService
    wave_service: WaveService
    event_service: EventService
    panel_service: PanelService
    backup_service: BackupService
    parser_service: ParserService
    boss_import: BossImportService
    rate_limiter: RateLimiter
