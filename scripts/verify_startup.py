#!/usr/bin/env python3
"""Smoke tests: validation, SQLite, bosses.json, /start handler."""

from __future__ import annotations

import asyncio
import json
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config
from bot import RaidBotApp
from database.boss_schema import normalize_document
from database.bosses import BossesDB, DEFAULT_BOSSES
from handlers.start import cmd_start


def _ok(msg: str) -> None:
    print(f"  OK: {msg}")


def _fail(msg: str) -> None:
    print(f"  FAIL: {msg}")
    raise SystemExit(1)


async def check_validation() -> None:
    app = RaidBotApp()
    try:
        app.validate_startup()
    except Exception as e:
        _fail(f"validate_startup: {e}")
    _ok("startup validation")


async def check_bosses_json_auto() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"
        data.mkdir()
        bosses_path = data / "bosses.json"
        assert not bosses_path.exists()
        orig = config.BOSSes_JSON
        config.BOSSes_JSON = bosses_path
        try:
            db = BossesDB()
            db.path = bosses_path
            db._ensure_file()
            assert bosses_path.exists()
            raw = json.loads(bosses_path.read_text(encoding="utf-8"))
            bosses = normalize_document(raw)
            assert "15" in bosses or len(bosses) >= 1
            _ok(f"bosses.json auto-created ({len(bosses)} bosses)")
        finally:
            config.BOSSes_JSON = orig


async def check_sqlite_tables() -> None:
    app = RaidBotApp()
    ctx = await app.init_db()
    expected = {
        config.USERS_DB: "users",
        config.RESPAWNS_DB: "respawns",
        config.EVENTS_DB: "events",
        config.PANELS_DB: "panels",
        config.SUBSCRIPTIONS_DB: "subscriptions",
        config.NOTIFY_SETTINGS_DB: "chat_wave",
        config.CHAT_SETTINGS_DB: "chat_settings",
    }
    for db_path, table in expected.items():
        if not db_path.exists():
            _fail(f"missing db file {db_path.name}")
        con = sqlite3.connect(db_path)
        cur = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table,),
        )
        if not cur.fetchone():
            _fail(f"table {table} not in {db_path.name}")
        con.close()
        _ok(f"{db_path.name} -> {table}")
    await ctx.bot.session.close()
    for db in (
        ctx.users,
        ctx.respawns_db,
        ctx.events_db,
        ctx.panels_db,
        ctx.subs,
        ctx.notify_settings,
        ctx.chat_settings,
    ):
        await db.close()


async def check_start_handler() -> None:
    app = RaidBotApp()
    ctx = await app.init_db()
    captured: list[str] = []

    async def fake_answer(text: str, **kwargs) -> MagicMock:
        captured.append(text)
        return MagicMock()

    message = MagicMock()
    message.from_user = SimpleNamespace(id=999001, username="verify_bot")
    message.chat = SimpleNamespace(id=999001, type="private")
    message.answer = AsyncMock(side_effect=fake_answer)

    await cmd_start(message, ctx)
    if not captured:
        _fail("/start did not call message.answer")
    if "Raid Tracker" not in captured[0] and "Lineage" not in captured[0]:
        _fail(f"/start unexpected text: {captured[0][:80]}")
    _ok(f"/start handler responds ({len(captured[0])} chars)")

    try:
        me = await asyncio.wait_for(ctx.bot.get_me(), timeout=15)
        _ok(f"Bot API: @{me.username} (id={me.id})")
    except Exception as e:
        print(f"  WARN: Telegram API unreachable ({e.__class__.__name__}) — handler OK")

    await ctx.bot.session.close()
    for db in (
        ctx.users,
        ctx.respawns_db,
        ctx.events_db,
        ctx.panels_db,
        ctx.subs,
        ctx.notify_settings,
        ctx.chat_settings,
    ):
        await db.close()


async def main() -> None:
    print("=== Raid Bot verify ===\n")
    if not config.BOT_TOKEN:
        _fail("BOT_TOKEN missing in .env")
    await check_validation()
    await check_bosses_json_auto()
    await check_sqlite_tables()
    await check_start_handler()
    print("\n=== All checks passed ===")


if __name__ == "__main__":
    asyncio.run(main())
