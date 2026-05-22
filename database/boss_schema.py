"""Boss JSON schema: categories, validation, normalization, future fields."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

BOSS_CATEGORIES = frozenset(
    {"field", "world", "dungeon", "toi", "event", "epic"}
)

# Required for runtime; optional keys are preserved for future use.
REQUIRED_FIELDS = frozenset({"name", "respawn_hours", "chance"})
KNOWN_FIELDS = frozenset(
    {
        "name",
        "category",
        "region",
        "respawn_hours",
        "chance",
        "aliases",
        "enabled",
        "notes",
        "level",
        "zone",
        "tags",
    }
)

DEFAULTS: dict[str, Any] = {
    "name": "",
    "category": "field",
    "region": "global",
    "respawn_hours": 6.0,
    "chance": 0,
    "aliases": [],
    "enabled": True,
}


class BossSchemaError(ValueError):
    pass


def normalize_boss_entry(raw: dict[str, Any]) -> dict[str, Any]:
    """Merge defaults, validate, keep unknown keys for forward compatibility."""
    if not isinstance(raw, dict):
        raise BossSchemaError("Boss entry must be an object")
    out = deepcopy(DEFAULTS)
    future: dict[str, Any] = {}
    for key, value in raw.items():
        if key in KNOWN_FIELDS:
            out[key] = value
        else:
            future[key] = value
    out.update(future)

    name = str(out.get("name", "")).strip()
    if not name:
        raise BossSchemaError("name is required")
    out["name"] = name

    cat = str(out.get("category", "field")).lower().strip()
    if cat not in BOSS_CATEGORIES:
        raise BossSchemaError(
            f"invalid category '{cat}', allowed: {', '.join(sorted(BOSS_CATEGORIES))}"
        )
    out["category"] = cat

    out["region"] = str(out.get("region", "global")).strip() or "global"

    try:
        out["respawn_hours"] = float(out["respawn_hours"])
    except (TypeError, ValueError) as e:
        raise BossSchemaError("respawn_hours must be a number") from e

    try:
        out["chance"] = int(out["chance"])
    except (TypeError, ValueError) as e:
        raise BossSchemaError("chance must be an integer") from e

    aliases = out.get("aliases") or []
    if not isinstance(aliases, list):
        raise BossSchemaError("aliases must be a list")
    out["aliases"] = [
        str(a).strip().lower()
        for a in aliases
        if str(a).strip()
    ]

    out["enabled"] = bool(out.get("enabled", True))
    return out


def unwrap_bosses_document(raw: Any) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """
    Accept flat {id: boss} or wrapped {meta, bosses}.
    Returns (bosses_dict, meta_or_none).
    """
    if not isinstance(raw, dict):
        raise BossSchemaError("Root must be a JSON object")
    if "bosses" in raw and isinstance(raw["bosses"], dict):
        meta = raw.get("meta") if isinstance(raw.get("meta"), dict) else None
        return raw["bosses"], meta
    # Flat legacy / export format
    if all(isinstance(v, dict) for v in raw.values()):
        return raw, None
    raise BossSchemaError("Unrecognized bosses.json structure")


def normalize_document(raw: Any) -> dict[str, dict[str, Any]]:
    bosses_raw, _ = unwrap_bosses_document(raw)
    result: dict[str, dict[str, Any]] = {}
    for boss_id, entry in bosses_raw.items():
        bid = str(boss_id).strip()
        if not bid:
            raise BossSchemaError("Boss id cannot be empty")
        result[bid] = normalize_boss_entry(entry)
    return result


def build_export_document(
    bosses: dict[str, dict[str, Any]],
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Wrapped format for import/export packs."""
    return {
        "meta": meta
        or {
            "schema_version": 1,
            "format": "raid_bot_bosses",
        },
        "bosses": bosses,
    }
