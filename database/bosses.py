"""Boss definitions: importable JSON, mtime cache, indexed search (1000+)."""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Literal

import config
from database.boss_schema import (
    BossSchemaError,
    build_export_document,
    normalize_boss_entry,
    normalize_document,
    unwrap_bosses_document,
)
from database.boss_index import BossIndex

ImportMode = Literal["merge", "overwrite", "fill_missing"]

DEFAULT_BOSSES = {
    "15": {
        "name": "Queen Ant",
        "category": "field",
        "region": "global",
        "respawn_hours": 6,
        "chance": 33,
        "aliases": ["qa"],
    },
    "27": {
        "name": "Orfen",
        "category": "world",
        "region": "global",
        "respawn_hours": 48,
        "chance": 50,
        "aliases": ["orfen"],
    },
    "30": {
        "name": "Rahha",
        "category": "field",
        "region": "global",
        "respawn_hours": 24,
        "chance": 40,
        "aliases": ["rahha"],
    },
}


class BossesDB:
    def __init__(self) -> None:
        self.path = config.BOSSes_JSON
        self._cache: dict[str, dict[str, Any]] | None = None
        self._index: BossIndex | None = None
        self._cache_mtime: float = 0.0
        self._cache_loaded_at: float = 0.0

    def _ensure_file(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._save_atomic(DEFAULT_BOSSES)

    def _file_mtime(self) -> float:
        if not self.path.exists():
            return 0.0
        return self.path.stat().st_mtime

    def _cache_valid(self) -> bool:
        return (
            self._cache is not None
            and self._index is not None
            and self._cache_mtime == self._file_mtime()
        )

    def _rebuild_index(self, data: dict[str, dict[str, Any]]) -> None:
        self._index = BossIndex.build(data)

    def _save_atomic(self, data: dict[str, dict[str, Any]], compact: bool = False) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        export = build_export_document(data)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                if compact or len(data) > 200:
                    json.dump(
                        export,
                        f,
                        ensure_ascii=False,
                        separators=(",", ":"),
                    )
                else:
                    json.dump(export, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
        except Exception:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
        self.invalidate_cache()

    def invalidate_cache(self) -> None:
        self._cache = None
        self._index = None
        self._cache_mtime = 0.0

    def _read_file_raw(self) -> Any:
        self._ensure_file()
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    async def load(self, force: bool = False) -> dict[str, dict[str, Any]]:
        if not force and self._cache_valid():
            return self._cache  # type: ignore[return-value]

        raw = self._read_file_raw()
        self._cache = normalize_document(raw)
        self._cache_mtime = self._file_mtime()
        self._cache_loaded_at = time.monotonic()
        self._rebuild_index(self._cache)
        return self._cache

    async def get_index(self, force: bool = False) -> BossIndex:
        await self.load(force=force)
        assert self._index is not None
        return self._index

    async def save(self, data: dict[str, dict[str, Any]]) -> None:
        normalized = {str(k): normalize_boss_entry(v) for k, v in data.items()}
        self._save_atomic(normalized, compact=len(normalized) > 200)

    async def get_all(self, category: str | None = None) -> dict[str, dict[str, Any]]:
        data = await self.load()
        if not category:
            return data
        idx = await self.get_index()
        allowed = idx.ids_by_category(category)
        return {k: v for k, v in data.items() if k in allowed}

    async def get(self, boss_id: str) -> dict[str, Any] | None:
        idx = await self.get_index()
        return idx.get(str(boss_id))

    async def resolve_key(self, query: str) -> str | None:
        idx = await self.get_index()
        return idx.resolve_exact(query)

    async def search(
        self,
        query: str,
        limit: int = 15,
        category: str | None = None,
    ) -> list[str]:
        idx = await self.get_index()
        return idx.search_ids(query, limit=limit, category=category)

    async def search_detailed(
        self,
        query: str,
        limit: int = 15,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        idx = await self.get_index()
        hits = idx.search_partial(query, limit=limit, category=category)
        return [
            {
                "boss_id": h.boss_id,
                "score": h.score,
                "match_type": h.match_type,
                "boss": idx.get(h.boss_id),
            }
            for h in hits
        ]

    async def list_categories(self) -> dict[str, int]:
        idx = await self.get_index()
        return dict(idx.stats().get("categories", {}))

    async def cache_info(self) -> dict[str, Any]:
        idx = await self.get_index()
        return {
            "path": str(self.path),
            "mtime": self._cache_mtime,
            "loaded_ago_sec": round(time.monotonic() - self._cache_loaded_at, 2)
            if self._cache_loaded_at
            else None,
            **idx.stats(),
        }

    async def import_from_path(
        self,
        path: Path,
        mode: ImportMode = "merge",
    ) -> dict[str, int]:
        """
        Import external JSON (flat or wrapped).
        merge: add new ids only
        overwrite: replace same ids
        fill_missing: update only missing fields on existing ids
        """
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        incoming, _ = unwrap_bosses_document(raw)
        normalized = {
            str(k): normalize_boss_entry(v) for k, v in incoming.items()
        }
        current = await self.load()
        added = updated = skipped = 0

        for bid, entry in normalized.items():
            if bid not in current:
                current[bid] = entry
                added += 1
                continue
            if mode == "merge":
                skipped += 1
                continue
            if mode == "overwrite":
                current[bid] = entry
                updated += 1
                continue
            if mode == "fill_missing":
                merged = dict(current[bid])
                for key, val in entry.items():
                    if key not in merged or merged[key] in (None, "", []):
                        merged[key] = val
                current[bid] = normalize_boss_entry(merged)
                updated += 1

        await self.save(current)
        return {"added": added, "updated": updated, "skipped": skipped, "total": len(current)}

    async def import_from_manifest(
        self,
        manifest_path: Path | None = None,
        mode: ImportMode = "merge",
    ) -> dict[str, Any]:
        manifest_path = manifest_path or config.BOSS_MANIFEST
        if not manifest_path.exists():
            return {"files": 0, "results": []}
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)
        files = manifest.get("files") or []
        mode = manifest.get("mode", mode)
        results = []
        for rel in files:
            path = config.DATA_DIR / rel
            if not path.exists():
                results.append({"file": rel, "error": "not_found"})
                continue
            try:
                stats = await self.import_from_path(path, mode=mode)
                results.append({"file": rel, **stats})
            except (BossSchemaError, json.JSONDecodeError) as e:
                results.append({"file": rel, "error": str(e)})
        return {"files": len(files), "results": results}

    async def add(
        self,
        boss_id: str,
        name: str,
        respawn_hours: float,
        chance: int,
        aliases: list[str] | None = None,
        category: str = "field",
        region: str = "global",
        **extra: Any,
    ) -> None:
        entry = normalize_boss_entry(
            {
                "name": name,
                "respawn_hours": respawn_hours,
                "chance": chance,
                "aliases": aliases or [],
                "category": category,
                "region": region,
                **extra,
            }
        )
        data = await self.load()
        data[str(boss_id)] = entry
        await self.save(data)

    async def update_field(self, boss_id: str, field: str, value: Any) -> bool:
        data = await self.load()
        bid = str(boss_id)
        if bid not in data:
            return False
        field = field.lower()
        mapping = {
            "respawn": "respawn_hours",
            "respawn_hours": "respawn_hours",
            "chance": "chance",
            "name": "name",
            "category": "category",
            "region": "region",
            "enabled": "enabled",
        }
        key = mapping.get(field, field)
        if key not in data[bid] and key not in ("aliases",):
            data[bid][key] = value
        elif key == "aliases":
            if isinstance(value, str):
                data[bid]["aliases"] = [a.strip() for a in value.split(",") if a.strip()]
            else:
                data[bid]["aliases"] = value
        else:
            data[bid][key] = value
        data[bid] = normalize_boss_entry(data[bid])
        await self.save(data)
        return True

    async def delete(self, boss_id: str) -> bool:
        data = await self.load()
        if str(boss_id) not in data:
            return False
        del data[str(boss_id)]
        await self.save(data)
        return True

    def reload_if_changed(self) -> bool:
        """Sync reload when file changed externally (import script)."""
        if self._cache is None:
            return False
        if self._file_mtime() != self._cache_mtime:
            self.invalidate_cache()
            return True
        return False
