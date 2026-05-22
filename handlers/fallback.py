"""Catch invalid commands and unknown text without crashing."""

from __future__ import annotations

from aiogram import Router
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user

router = Router()


@router.message()
async def unknown_message(message: Message, ctx: AppContext) -> None:
    if not message.text or not message.text.startswith("/"):
        return
    await ensure_user(message, ctx)
    cmd = message.text.split()[0].split("@")[0].lower()
    await message.answer(
        f"❓ Команда <code>{cmd}</code> не распознана.\n\n"
        "Доступно: /start /list /track /panel /help",
        parse_mode="HTML",
    )
