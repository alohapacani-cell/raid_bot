"""Subscribe / unsubscribe commands."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user, chat_id_from

router = Router()


@router.message(Command("subscribe"))
async def cmd_subscribe(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("/subscribe id")
        return
    boss_key = await ctx.bosses.resolve_key(parts[1])
    if not boss_key:
        await message.answer("❌ Босс не найден.")
        return
    chat_id = chat_id_from(message)
    await ctx.subs.subscribe(user["user_id"], chat_id, boss_key)
    boss = await ctx.bosses.get(boss_key)
    await message.answer(f"🔔 Подписка на {boss['name']} ({boss_key})")


@router.message(Command("unsubscribe"))
async def cmd_unsubscribe(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        subs = await ctx.subs.list_user(user["user_id"], chat_id_from(message))
        await message.answer(
            "Подписки: " + (", ".join(subs) if subs else "нет")
        )
        return
    boss_key = await ctx.bosses.resolve_key(parts[1])
    if not boss_key:
        await message.answer("❌ Босс не найден.")
        return
    chat_id = chat_id_from(message)
    await ctx.subs.unsubscribe(user["user_id"], chat_id, boss_key)
    await message.answer(f"🔕 Отписка от {boss_key}")
