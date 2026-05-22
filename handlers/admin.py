"""Admin role management."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user
from utils.permissions import can_admin, Role
from utils.logger import log_action
from keyboards.inline import admin_boss_kb

router = Router()


@router.message(Command("setrole"))
async def cmd_setrole(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    if not can_admin(user["role"], user["user_id"]):
        await message.answer("❌ Только ADMIN.")
        return
    parts = (message.text or "").split()
    if len(parts) != 3:
        await message.answer("/setrole user_id role")
        return
    uid, role = int(parts[1]), parts[2].upper()
    if role not in {r.value for r in Role}:
        await message.answer("Роли: USER, TRACKER, ADMIN")
        return
    await ctx.users.upsert(uid)
    await ctx.users.set_role(uid, role)
    log_action(user["user_id"], user.get("username"), "/setrole", None, f"{uid}:{role}")
    await message.answer(f"✅ Роль {role} для {uid}")


@router.message(Command("roles"))
async def cmd_roles(message: Message, ctx: AppContext) -> None:
    await ensure_user(message, ctx)
    await message.answer("USER — просмотр\nTRACKER — /track, ивенты\nADMIN — полный доступ")


@router.message(Command("users"))
async def cmd_users(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    if not can_admin(user["role"], user["user_id"]):
        await message.answer("❌ Только ADMIN.")
        return
    users = await ctx.users.list_users()
    if not users:
        await message.answer("Пользователей нет.")
        return
    lines = [
        f"{u['user_id']} @{u['username'] or '-'} — {u['role']} ({u['timezone']})"
        for u in users
    ]
    await message.answer("\n".join(lines))


@router.message(Command("admin"))
async def cmd_admin_panel(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    if not can_admin(user["role"], user["user_id"]):
        await message.answer("❌ Только ADMIN.")
        return
    await message.answer("🛠 Admin UI", reply_markup=admin_boss_kb())
