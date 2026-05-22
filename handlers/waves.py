"""Wave commands."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user, chat_id_from
from utils.formatter import fmt_wave_header, fmt_wave_bosses
from utils.permissions import can_admin

router = Router()


@router.message(Command("waves"))
async def cmd_waves(message: Message, ctx: AppContext) -> None:
    await ensure_user(message, ctx)
    chat_id = chat_id_from(message)
    wave = await ctx.wave_service.get_nearest_wave(chat_id)
    if not wave:
        await message.answer("🌊 Нет предстоящих респов для волны.")
        return
    text = (
        fmt_wave_header(wave["minutes"], wave["count"])
        + "\n\n"
        + fmt_wave_bosses(wave["bosses"])
    )
    await message.answer(text)


@router.message(Command("setwave"))
async def cmd_setwave(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    if not can_admin(user["role"], user["user_id"]):
        await message.answer("❌ Только ADMIN.")
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("/setwave 5")
        return
    minutes = max(1, min(120, int(parts[1])))
    chat_id = chat_id_from(message)
    await ctx.notify_settings.set_wave_minutes(chat_id, minutes)
    await message.answer(f"✅ Окно волны: {minutes} мин.")
