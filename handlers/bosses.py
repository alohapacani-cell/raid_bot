"""Boss list, track — MVP core commands."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from context import AppContext
from database.boss_schema import BOSS_CATEGORIES
from handlers.common import ensure_user, chat_id_from
from handlers.track_parse import parse_track_args
from services.boss_resolve_service import BossResolveResult
from utils.formatter import fmt_boss_list, fmt_search_results
from utils.permissions import can_track, can_admin
from utils.logger import log_action
from utils.message_split import split_message
from keyboards.inline import bosses_list_kb

router = Router()


async def _send_list(message: Message, text: str, boss_ids: list[str]) -> None:
    parts = split_message(text)
    for i, part in enumerate(parts):
        kb = bosses_list_kb(boss_ids) if i == len(parts) - 1 else None
        await message.answer(part, reply_markup=kb)


@router.message(Command("list"))
async def cmd_list(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    chat_id = chat_id_from(message)
    parts = (message.text or "").split(maxsplit=1)
    category = parts[1].lower().strip() if len(parts) > 1 else None
    if category and category not in BOSS_CATEGORIES:
        await message.answer(
            f"❌ Категория: {', '.join(sorted(BOSS_CATEGORIES))}\nПример: /list field"
        )
        return
    items = await ctx.respawn_service.get_sorted_list(chat_id)
    if category:
        items = [i for i in items if i.get("category") == category]
    display = ctx.respawn_service.items_for_display(items)
    text = fmt_boss_list(display, user["timezone"])
    if category:
        text = f"📋 <b>{category}</b>\n\n{text}"
    ids = [i["boss_id"] for i in items]
    await _send_list(message, text, ids)


@router.message(Command("find"))
async def cmd_find(message: Message, ctx: AppContext) -> None:
    await ensure_user(message, ctx)
    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 2:
        await message.answer("/find queen\n/find qa")
        return
    query = parts[1]
    category = parts[2].lower() if len(parts) > 2 else None
    if category and category not in BOSS_CATEGORIES:
        await message.answer(f"Категории: {', '.join(sorted(BOSS_CATEGORIES))}")
        return
    hits = await ctx.bosses.search_detailed(query, limit=15, category=category)
    await message.answer(fmt_search_results(hits), parse_mode="HTML")


@router.message(Command("track"))
async def cmd_track(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    if not can_track(user["role"], user["user_id"]):
        await message.answer("❌ Нужна роль TRACKER или ADMIN.")
        return

    parsed = parse_track_args(message.text or "")
    if not parsed:
        await message.answer(
            "❌ Формат: /track <босс> HH:MM\n\n"
            "Примеры:\n"
            "/track 15 22:00\n"
            "/track qa 22:00\n"
            "/track queen 22:00\n"
            '/track "Queen Ant" 22:00'
        )
        return

    boss_q, h, mi = parsed
    chat_id = chat_id_from(message)
    result = await ctx.respawn_service.track_at_time(
        chat_id, boss_q, h, mi, user["user_id"], user["timezone"]
    )

    if isinstance(result, BossResolveResult):
        if result.status == "ambiguous":
            alt = await ctx.respawn_service.resolve.format_alternatives(
                result.alternatives
            )
            await message.answer(
                f"❓ Найдено несколько боссов по «{result.query}»:\n{alt}\n\n"
                "Уточните id или полное имя."
            )
            return
        if result.status == "not_found":
            hints = await ctx.bosses.search(boss_q, limit=5)
            if hints:
                await message.answer(
                    f"❌ Босс «{boss_q}» не найден.\nПохожие: {', '.join(hints)}"
                )
            else:
                await message.answer(f"❌ Босс «{boss_q}» не найден.")
            return
        await message.answer("❌ Укажите босса и время.")
        return

    if not result or not isinstance(result, tuple):
        await message.answer("❌ Не удалось сохранить респ.")
        return

    boss_key, nxt = result
    boss = await ctx.bosses.get(boss_key)
    if not boss:
        await message.answer("❌ Босс не найден.")
        return

    match_note = ""
    resolved = await ctx.respawn_service.resolve_boss(boss_q)
    if resolved.status == "partial":
        match_note = " (partial match)"

    log_action(
        user["user_id"],
        user.get("username"),
        "/track",
        boss_q,
        ctx.tz.format_for_user(nxt, user["timezone"]),
    )
    await message.answer(
        f"✅ {boss['name']} ({boss_key}){match_note}\n"
        f"☠️ Убит: {h:02d}:{mi:02d} ({user['timezone']})\n"
        f"⏳ Респ (МСК): {ctx.tz.format_for_user(nxt, user['timezone'])}"
    )
    await ctx.panel_service.refresh_chat(chat_id, user["timezone"])


# --- Admin / import commands kept minimal for MVP ---

@router.message(Command("importbosses"))
async def cmd_importbosses(message: Message, ctx: AppContext) -> None:
    user = await ensure_user(message, ctx)
    if not can_admin(user["role"], user["user_id"]):
        await message.answer("❌ Только ADMIN.")
        return
    result = await ctx.boss_import.import_manifest()
    lines = [f"📦 Импорт: {result['files']} файл(ов)"]
    for r in result.get("results", []):
        if "error" in r:
            lines.append(f"❌ {r['file']}: {r['error']}")
        else:
            lines.append(
                f"✅ {r['file']}: +{r.get('added', 0)} ~{r.get('updated', 0)}"
            )
    await message.answer("\n".join(lines))
