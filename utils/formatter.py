"""Message formatting for bosses, waves, events, panels."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import config
from services.timezone_service import TimezoneService

_tz = TimezoneService()

_CATEGORY_ICON = {
    "field": "🌿",
    "world": "🌍",
    "dungeon": "🏰",
    "toi": "🗼",
    "event": "🎉",
    "epic": "👑",
}


def fmt_respawn_line(
    boss_id: str,
    name: str,
    next_spawn: datetime | None,
    chance: int | float,
    user_tz: str | None = None,
    overdue: bool = False,
    category: str | None = None,
) -> str:
    icon = _CATEGORY_ICON.get((category or "field").lower(), "📌")
    lines = [f"{icon} {boss_id} {name}"]
    if next_spawn:
        display = _tz.format_for_user(next_spawn, user_tz)
        prefix = "⚠️ ПРОСРОЧЕН" if overdue else "⏳"
        lines.append(f"{prefix} {display}")
    else:
        lines.append("⏳ —")
    lines.append(f"💎 Шанс {int(chance)}%")
    return "\n".join(lines)


def fmt_boss_list(
    items: list[dict[str, Any]],
    user_tz: str | None = None,
) -> str:
    if not items:
        return "📋 Список боссов пуст."
    blocks = []
    for item in items:
        blocks.append(
            fmt_respawn_line(
                item["boss_id"],
                item["name"],
                item.get("next_spawn"),
                item.get("chance", 0),
                user_tz,
                item.get("overdue", False),
                item.get("category"),
            )
        )
    return "\n\n".join(blocks)


def fmt_search_results(hits: list[dict[str, Any]]) -> str:
    if not hits:
        return "🔍 Ничего не найдено."
    lines = []
    for h in hits:
        b = h.get("boss") or {}
        icon = _CATEGORY_ICON.get(str(b.get("category", "field")).lower(), "📌")
        aliases = ", ".join(b.get("aliases") or []) or "—"
        lines.append(
            f"{icon} <b>{h['boss_id']}</b> {b.get('name', '?')}\n"
            f"   {b.get('category', 'field')} · 💎{b.get('chance', 0)}% · {aliases}"
        )
    return "🔍 <b>Найдено:</b>\n\n" + "\n\n".join(lines)


def fmt_wave_header(minutes: int, count: int) -> str:
    mass = "\n🔥 MASS RESPAWN" if count >= 5 else ""
    return f"🔥 Ближайшая волна\n\n⏳ Через {minutes} минут{mass}"


def fmt_wave_bosses(lines: list[str]) -> str:
    return "\n".join(lines)


def fmt_event_line(event_id: int, title: str, event_time: datetime, user_tz: str | None) -> str:
    t = _tz.format_for_user(event_time, user_tz)
    return f"#{event_id} {title}\n📅 {t}"


def fmt_panel_title() -> str:
    return "📊 <b>Raid Panel</b> (МСК хранение, отображение в вашем TZ)"


def fmt_version() -> str:
    return f"🤖 Lineage 2M Raid Tracker\nВерсия: <b>{config.VERSION}</b>"
