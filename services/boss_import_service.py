"""Import packs into bosses.json — API-ready layer."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import config
from database.bosses import BossesDB, ImportMode
from database.boss_schema import BossSchemaError, normalize_document
import json

ImportModeType = Literal["merge", "overwrite", "fill_missing"]


class BossImportService:
    def __init__(self, bosses_db: BossesDB) -> None:
        self.bosses = bosses_db

    async def import_file(
        self, path: Path, mode: ImportModeType = "merge"
    ) -> dict[str, Any]:
        if not path.exists():
            raise FileNotFoundError(str(path))
        stats = await self.bosses.import_from_path(path, mode=mode)
        return {"ok": True, "path": str(path), **stats}

    async def import_manifest(
        self, mode: ImportModeType | None = None
    ) -> dict[str, Any]:
        return await self.bosses.import_from_manifest(mode=mode or "merge")

    async def validate_file(self, path: Path) -> dict[str, Any]:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        bosses = normalize_document(raw)
        return {"ok": True, "count": len(bosses), "ids_sample": list(bosses.keys())[:5]}

    def list_import_dir(self) -> list[str]:
        root = config.BOSS_IMPORT_DIR
        if not root.exists():
            return []
        return sorted(
            str(p.relative_to(config.DATA_DIR))
            for p in root.glob("**/*.json")
            if p.is_file()
        )

    async def reload_cache(self) -> dict[str, Any]:
        self.bosses.invalidate_cache()
        await self.bosses.load(force=True)
        return await self.bosses.cache_info()
