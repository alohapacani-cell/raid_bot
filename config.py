"""Application configuration loaded from environment."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / os.getenv("DATABASE_PATH", "data")
LOGS_DIR = BASE_DIR / "logs"

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS: set[int] = {
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
DEV_MODE = os.getenv("DEV_MODE", "false").lower() in ("1", "true", "yes")
MVP_MODE = os.getenv("MVP_MODE", "true").lower() in ("1", "true", "yes")
ENABLE_NOTIFICATIONS = os.getenv("ENABLE_NOTIFICATIONS", "true").lower() in (
    "1",
    "true",
    "yes",
)

BOSSes_JSON = DATA_DIR / "bosses.json"
BOSS_MANIFEST = DATA_DIR / "bosses.manifest.json"
BOSS_IMPORT_DIR = DATA_DIR / "import"
BOSS_SCHEMA = DATA_DIR / "bosses.schema.json"
BOSS_IMPORT_ON_START = os.getenv("BOSS_IMPORT_ON_START", "false").lower() in (
    "1",
    "true",
    "yes",
)
USERS_DB = DATA_DIR / "users.db"
RESPAWNS_DB = DATA_DIR / "respawns.db"
EVENTS_DB = DATA_DIR / "events.db"
PANELS_DB = DATA_DIR / "panels.db"
SUBSCRIPTIONS_DB = DATA_DIR / "subscriptions.db"
NOTIFY_SETTINGS_DB = DATA_DIR / "notify_settings.db"
CHAT_SETTINGS_DB = DATA_DIR / "chat_settings.db"

BACKUP_DIR = DATA_DIR / "backups"
MOSCOW_TZ = "Europe/Moscow"
VERSION = "1.0.0"

BACKGROUND_INTERVAL_SEC = 45
NOTIFY_OFFSETS_MINUTES = (60, 30, 10, 5, 0)
WAVE_DEFAULT_MINUTES = 5
