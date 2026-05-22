"""Panel command."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user, chat_id_from

router = Router()


@router.message(Command("panel"))
async def cmd_panel(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    chat_id = chat_id_from(message)
    mid = await ctx.panel_service.create_or_refresh(chat_id, user["timezone"])
    if mid:
        await message.answer("📊 Панель создана/обновлена.")
