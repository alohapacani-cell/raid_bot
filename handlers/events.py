"""Event commands."""

from __future__ import annotations

import re

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user, chat_id_from
from utils.formatter import fmt_event_line
from utils.permissions import can_track
from utils.logger import log_action
from utils.helpers import parse_time_hhmm, parse_date_ddmmyyyy

router = Router()


@router.message(Command("event"))
async def cmd_event(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    if not can_track(user["role"], user["user_id"]):
        await message.answer("❌ Нужна роль TRACKER.")
        return
    m = re.match(
        r'^/event\s+"([^"]+)"\s+(\d{1,2}:\d{2})\s+(\d{2}\.\d{2}\.\d{4})\s*$',
        (message.text or "").strip(),
    )
    if not m:
        await message.answer('/event "Siege Giran" 20:00 25.05.2026')
        return
    title = m.group(1)
    tp = parse_time_hhmm(m.group(2))
    dp = parse_date_ddmmyyyy(m.group(3))
    if not tp or not dp:
        await message.answer("❌ Неверные дата/время.")
        return
    h, mi = tp
    d, mo, y = dp
    chat_id = chat_id_from(message)
    eid = await ctx.event_service.create(
        chat_id, title, h, mi, d, mo, y, user["user_id"], user["timezone"]
    )
    log_action(user["user_id"], user.get("username"), "/event", None, title)
    await message.answer(f"✅ Ивент #{eid} «{title}» создан.")


@router.message(Command("events"))
async def cmd_events(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    chat_id = chat_id_from(message)
    events = await ctx.event_service.list_chat(chat_id)
    if not events:
        await message.answer("📅 Ивентов нет.")
        return
    lines = [
        fmt_event_line(e["id"], e["title"], e["event_dt"], user["timezone"])
        for e in events
    ]
    await message.answer("\n\n".join(lines))


@router.message(Command("delevent"))
async def cmd_delevent(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("/delevent id")
        return
    chat_id = chat_id_from(message)
    ok = await ctx.event_service.delete(int(parts[1]), chat_id)
    await message.answer("✅ Удалён." if ok else "❌ Не найден.")
