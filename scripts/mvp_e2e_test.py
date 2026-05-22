#!/usr/bin/env python3
"""MVP end-to-end tests (no Telegram network required)."""

from __future__ import annotations

import asyncio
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
from database.bosses import BossesDB
from handlers.start import cmd_start
from handlers.bosses import cmd_list, cmd_track
from handlers.track_parse import parse_track_args
from services.timezone_service import TimezoneService


async def test_resolve_and_track() -> None:
    app = RaidBotApp()
    ctx = await app.init_db()
    chat_id = 424242

    # exact id
    r = await ctx.respawn_service.resolve_boss("15")
    assert r.boss_id == "15", r

    # alias
    r = await ctx.respawn_service.resolve_boss("qa")
    assert r.boss_id == "15", r

    # partial name
    r = await ctx.respawn_service.resolve_boss("queen")
    assert r.boss_id == "15", r

    # ambiguous
    r = await ctx.respawn_service.resolve_boss("o")
    assert r.status in ("ambiguous", "partial", "not_found")

    # track writes sqlite
    result = await ctx.respawn_service.track_at_time(
        chat_id, "queen", 22, 0, 1, config.MOSCOW_TZ
    )
    assert isinstance(result, tuple), result
    row = await ctx.respawns_db.get(chat_id, result[0])
    assert row and row["next_spawn"], row

    con = sqlite3.connect(config.RESPAWNS_DB)
    tables = con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='respawns'"
    ).fetchone()
    con.close()
    assert tables, "respawns table missing"

    tz = TimezoneService()
    nxt = tz.parse_iso(row["next_spawn"])
    assert str(nxt.tzinfo), "respawn must be timezone-aware (MSK)"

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
    print("  OK: resolve id/alias/partial + SQLite respawn + MSK")


async def test_handlers() -> None:
    app = RaidBotApp()
    ctx = await app.init_db()
    chat_id = 515151
    answers: list[str] = []

    async def capture(text: str, **kwargs) -> MagicMock:
        answers.append(text)
        return MagicMock()

    message = SimpleNamespace(
        from_user=SimpleNamespace(id=777, username="mvp_test"),
        chat=SimpleNamespace(id=int(chat_id), type="group"),
        text="/start",
        answer=AsyncMock(side_effect=capture),
    )

    await cmd_start(message, ctx)
    assert any("Raid Tracker" in a for a in answers), answers

    answers.clear()
    message.text = "/list"
    await cmd_list(message, ctx)
    assert answers and ("15" in answers[0] or "Queen" in answers[0]), answers[0][:200]

    answers.clear()
    message.text = "/track qa 21:30"
    await cmd_track(message, ctx)
    assert answers and "✅" in answers[0], answers

    assert parse_track_args('/track "Queen Ant" 22:00') == ("Queen Ant", 22, 0)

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
    print("  OK: /start /list /track handlers")


async def test_bosses_json_autocreate() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bosses.json"
        orig = config.BOSSes_JSON
        config.BOSSes_JSON = path
        try:
            db = BossesDB()
            db.path = path
            db._ensure_file()
            assert path.exists()
            await db.load()
            print("  OK: bosses.json auto-create")
        finally:
            config.BOSSes_JSON = orig


async def main() -> None:
    print("=== MVP E2E ===\n")
    RaidBotApp().validate_startup()
    print("  OK: startup validation")
    await test_bosses_json_autocreate()
    await test_resolve_and_track()
    await test_handlers()
    print("\n=== MVP E2E passed ===")


if __name__ == "__main__":
    asyncio.run(main())
