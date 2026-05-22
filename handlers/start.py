"""Start, help, version, timezone."""

from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from context import AppContext
from handlers.common import ensure_user
from keyboards.inline import main_menu_kb
from utils.formatter import fmt_version
from utils.logger import log_action
from services.timezone_service import TimezoneService

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    log_action(user["user_id"], user.get("username"), "/start")
    await message.answer(
        "👋 <b>Lineage 2M Raid Tracker</b>\n\n"
        "Отслеживание респов, волн, ивентов.\n"
        "Все таймеры хранятся в <b>МСК</b>.\n\n"
        "Команды: /list /track /panel /help\n"
        "Поиск босса: id, alias или имя (например /track queen 22:00)\n"
        "/notify on|off /timezone UTC+7",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


@router.message(Command("help"))
async def cmd_help(message: Message, ctx: AppContext) -> None:
    await ensure_user(message, ctx)
    await message.answer(
        "📖 <b>Справка</b>\n"
        "/list — боссы\n"
        "/track id HH:MM — отметить убийство\n"
        "/waves — ближайшая волна\n"
        "/setwave 5 — окно волны (мин)\n"
        "/event \"название\" HH:MM DD.MM.YYYY\n"
        "/panel — авто-панель\n"
        "/subscribe id /unsubscribe id\n"
        "/timezone UTC+7\n"
        "/version",
        parse_mode="HTML",
    )


@router.message(Command("version"))
async def cmd_version(message: Message, ctx: AppContext) -> None:
    await ensure_user(message, ctx)
    await message.answer(fmt_version(), parse_mode="HTML")


@router.message(Command("timezone"))
async def cmd_timezone(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            f"Текущий TZ: <b>{user['timezone']}</b>\n"
            "Пример: /timezone UTC+7 или /timezone +4",
            parse_mode="HTML",
        )
        return
    tz_svc = TimezoneService()
    parsed = tz_svc.parse_user_timezone(parts[1])
    if not parsed:
        await message.answer("❌ Не удалось распознать timezone.")
        return
    await ctx.users.set_timezone(user["user_id"], parsed)
    log_action(user["user_id"], user.get("username"), "/timezone", user["timezone"], parsed)
    await message.answer(f"✅ Timezone: <b>{parsed}</b>", parse_mode="HTML")


@router.message(Command("notify"))
async def cmd_notify(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    parts = (message.text or "").lower().split()
    if len(parts) < 2 or parts[1] not in ("on", "off"):
        await message.answer("Использование: /notify on или /notify off")
        return
    enabled = parts[1] == "on"
    await ctx.users.set_notify(user["user_id"], enabled)
    await message.answer(f"🔔 Уведомления: {'вкл' if enabled else 'выкл'}")
