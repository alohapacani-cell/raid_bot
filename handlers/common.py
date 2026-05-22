"""Shared handler helpers."""

from __future__ import annotations

from aiogram.types import Message, CallbackQuery

from context import AppContext
from utils.permissions import is_global_admin


async def ensure_user(event: Message | CallbackQuery, ctx: AppContext) -> dict:
    user = event.from_user
    assert user
    await ctx.users.upsert(user.id, user.username)
    row = await ctx.users.get(user.id)
    assert row
    if is_global_admin(user.id) and row["role"] != "ADMIN":
        await ctx.users.set_role(user.id, "ADMIN")
        row = await ctx.users.get(user.id)
    assert row
    return row


def chat_id_from(event: Message | CallbackQuery) -> int:
    chat = getattr(event, "chat", None)
    if chat is not None:
        return int(chat.id)
    msg = getattr(event, "message", None)
    if msg is not None and getattr(msg, "chat", None) is not None:
        return int(msg.chat.id)
    raise TypeError("Cannot resolve chat_id from event")
