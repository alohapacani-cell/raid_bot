"""Inline callback handlers with security checks."""

from __future__ import annotations

from aiogram import Router, F
from aiogram.types import CallbackQuery

from context import AppContext
from handlers.common import ensure_user, chat_id_from
from keyboards.inline import main_menu_kb, boss_card_kb, bosses_list_kb
from utils.formatter import fmt_boss_list, fmt_wave_header, fmt_wave_bosses
from utils.permissions import can_track
from utils.logger import log_action

router = Router()


def _verify_chat(callback: CallbackQuery, expected_chat: int) -> bool:
    if not callback.message:
        return False
    return callback.message.chat.id == expected_chat


@router.callback_query(F.data == "menu:main")
async def cb_menu_main(callback: CallbackQuery, ctx: AppContext) -> None:
    await ensure_user(callback, ctx)
    await callback.message.edit_text(
        "🏠 Главное меню",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:bosses")
async def cb_menu_bosses(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    if not _verify_chat(callback, chat_id):
        await callback.answer("❌", show_alert=True)
        return
    items = await ctx.respawn_service.get_sorted_list(chat_id)
    text = fmt_boss_list(
        ctx.respawn_service.items_for_display(items),
        user["timezone"],
    )
    ids = [i["boss_id"] for i in items]
    await callback.message.edit_text(text, reply_markup=bosses_list_kb(ids))
    await callback.answer()


@router.callback_query(F.data == "menu:waves")
async def cb_menu_waves(callback: CallbackQuery, ctx: AppContext) -> None:
    await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    wave = await ctx.wave_service.get_nearest_wave(chat_id)
    if not wave:
        text = "🌊 Нет волн."
    else:
        text = (
            fmt_wave_header(wave["minutes"], wave["count"])
            + "\n\n"
            + fmt_wave_bosses(wave["bosses"])
        )
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "menu:events")
async def cb_menu_events(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    events = await ctx.event_service.list_chat(chat_id)
    if not events:
        text = "📅 Ивентов нет."
    else:
        from utils.formatter import fmt_event_line

        text = "\n\n".join(
            fmt_event_line(e["id"], e["title"], e["event_dt"], user["timezone"])
            for e in events
        )
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "menu:subs")
async def cb_menu_subs(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    subs = await ctx.subs.list_user(user["user_id"], chat_id)
    text = "🔔 Подписки:\n" + ("\n".join(subs) if subs else "— пусто")
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("boss:"))
async def cb_boss_card(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    boss_id = callback.data.split(":", 1)[1]
    boss = await ctx.bosses.get(boss_id)
    if not boss:
        await callback.answer("❌", show_alert=True)
        return
    sub = await ctx.subs.is_subscribed(user["user_id"], chat_id, boss_id)
    resp = await ctx.respawns_db.get(chat_id, boss_id)
    extra = ""
    if resp and resp.get("next_spawn"):
        dt = ctx.tz.parse_iso(resp["next_spawn"])
        extra = f"\n⏳ {ctx.tz.format_for_user(dt, user['timezone'])}"
    await callback.message.edit_text(
        f"<b>{boss_id}</b> {boss['name']}{extra}\n💎 {boss.get('chance', 0)}%",
        reply_markup=boss_card_kb(boss_id, sub),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("kill:"))
async def cb_kill_now(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    if not can_track(user["role"], user["user_id"]):
        await callback.answer("❌ TRACKER+", show_alert=True)
        return
    chat_id = chat_id_from(callback)
    boss_id = callback.data.split(":", 1)[1]
    if not _verify_chat(callback, chat_id):
        await callback.answer("❌", show_alert=True)
        return
    nxt = await ctx.respawn_service.track_now(chat_id, boss_id, user["user_id"])
    if not nxt:
        await callback.answer("❌ Босс не найден", show_alert=True)
        return
    boss = await ctx.bosses.get(boss_id)
    log_action(user["user_id"], user.get("username"), "kill_now", boss_id, ctx.tz.to_iso(nxt))
    await callback.answer(f"☠️ {boss['name']} — респ обновлён")
    await ctx.panel_service.refresh_chat(chat_id, user["timezone"])
    try:
        await callback.message.edit_text(
            f"<b>{boss_id}</b> {boss['name']}\n"
            f"⏳ {ctx.tz.format_for_user(nxt, user['timezone'])} (МСК хранение)",
            reply_markup=boss_card_kb(boss_id, await ctx.subs.is_subscribed(
                user["user_id"], chat_id, boss_id
            )),
            parse_mode="HTML",
        )
    except Exception:
        pass


@router.callback_query(F.data.startswith("sub:"))
async def cb_sub_toggle(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    boss_id = callback.data.split(":", 1)[1]
    if await ctx.subs.is_subscribed(user["user_id"], chat_id, boss_id):
        await ctx.subs.unsubscribe(user["user_id"], chat_id, boss_id)
        sub = False
        await callback.answer("🔕 Отписались")
    else:
        await ctx.subs.subscribe(user["user_id"], chat_id, boss_id)
        sub = True
        await callback.answer("🔔 Подписались")
    await callback.message.edit_reply_markup(reply_markup=boss_card_kb(boss_id, sub))


@router.callback_query(F.data.startswith("edit:"))
async def cb_edit_hint(callback: CallbackQuery, ctx: AppContext) -> None:
    boss_id = callback.data.split(":", 1)[1]
    await callback.answer(f"Используйте /track {boss_id} HH:MM", show_alert=True)


@router.callback_query(F.data.startswith("hist:"))
async def cb_hist(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    boss_id = callback.data.split(":", 1)[1]
    resp = await ctx.respawns_db.get(chat_id, boss_id)
    if not resp:
        await callback.answer("История пуста", show_alert=True)
        return
    await callback.answer(
        f"Обновил: {resp['updated_by']}\n{resp['updated_at'][:16]}",
        show_alert=True,
    )


@router.callback_query(F.data == "panel:refresh")
async def cb_panel_refresh(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    await ctx.panel_service.create_or_refresh(chat_id, user["timezone"])
    await callback.answer("🔄")


@router.callback_query(F.data.startswith("bosspage:"))
async def cb_boss_page(callback: CallbackQuery, ctx: AppContext) -> None:
    user = await ensure_user(callback, ctx)
    chat_id = chat_id_from(callback)
    try:
        page = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await callback.answer("❌", show_alert=True)
        return
    items = await ctx.respawn_service.get_sorted_list(chat_id)
    text = fmt_boss_list(
        ctx.respawn_service.items_for_display(items),
        user["timezone"],
    )
    ids = [i["boss_id"] for i in items]
    await callback.message.edit_text(text, reply_markup=bosses_list_kb(ids, page))
    await callback.answer()
