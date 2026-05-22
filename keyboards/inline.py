"""Inline keyboards."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(text="📋 Боссы", callback_data="menu:bosses"),
        InlineKeyboardButton(text="🌊 Волны", callback_data="menu:waves"),
    )
    b.row(
        InlineKeyboardButton(text="📅 Ивенты", callback_data="menu:events"),
        InlineKeyboardButton(text="🔔 Подписки", callback_data="menu:subs"),
    )
    return b.as_markup()


def boss_card_kb(boss_id: str, subscribed: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(
            text="☠️ Убит сейчас",
            callback_data=f"kill:{boss_id}",
        )
    )
    b.row(
        InlineKeyboardButton(text="⏰ Изменить", callback_data=f"edit:{boss_id}"),
        InlineKeyboardButton(
            text="🔔 Отписаться" if subscribed else "🔔 Подписаться",
            callback_data=f"sub:{boss_id}",
        ),
    )
    b.row(InlineKeyboardButton(text="📜 История", callback_data=f"hist:{boss_id}"))
    b.row(InlineKeyboardButton(text="◀️ Меню", callback_data="menu:main"))
    return b.as_markup()


def admin_boss_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(text="➕ Добавить", callback_data="admin:add"),
        InlineKeyboardButton(text="✏️ Изменить", callback_data="admin:edit"),
    )
    b.row(InlineKeyboardButton(text="❌ Удалить", callback_data="admin:del"))
    b.row(InlineKeyboardButton(text="◀️ Меню", callback_data="menu:main"))
    return b.as_markup()


def panel_refresh_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="🔄 Обновить", callback_data="panel:refresh"))
    return b.as_markup()


def ocr_confirm_kb(boss_id: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(text="Подтвердить", callback_data=f"ocr:ok:{boss_id}"),
        InlineKeyboardButton(text="Отмена", callback_data="ocr:cancel"),
    )
    return b.as_markup()


def bosses_list_kb(boss_ids: list[str], page: int = 0, per_page: int = 8) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    start = page * per_page
    chunk = boss_ids[start : start + per_page]
    for bid in chunk:
        b.row(
            InlineKeyboardButton(text=f"#{bid}", callback_data=f"boss:{bid}")
        )
    nav = []
    if page > 0:
        nav.append(
            InlineKeyboardButton(text="⬅️", callback_data=f"bosspage:{page-1}")
        )
    if start + per_page < len(boss_ids):
        nav.append(
            InlineKeyboardButton(text="➡️", callback_data=f"bosspage:{page+1}")
        )
    if nav:
        b.row(*nav)
    b.row(InlineKeyboardButton(text="◀️ Меню", callback_data="menu:main"))
    return b.as_markup()
