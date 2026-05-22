#!/usr/bin/env python3
"""CLI: import boss packs into data/bosses.json without running the bot."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from database.bosses import BossesDB  # noqa: E402


async def main() -> None:
    parser = argparse.ArgumentParser(description="Import boss JSON packs")
    parser.add_argument(
        "--file",
        type=Path,
        help="Single import file (relative to data/ or absolute)",
    )
    parser.add_argument(
        "--manifest",
        action="store_true",
        help="Import all files from data/bosses.manifest.json",
    )
    parser.add_argument(
        "--mode",
        choices=("merge", "overwrite", "fill_missing"),
        default="merge",
    )
    parser.add_argument("--reload", action="store_true", help="Print cache stats after import")
    args = parser.parse_args()

    db = BossesDB()
    if args.manifest:
        result = await db.import_from_manifest()
        print("Manifest import:", result)
    elif args.file:
        path = args.file
        if not path.is_absolute():
            path = ROOT / "data" / path
        stats = await db.import_from_path(path, mode=args.mode)
        print(f"Imported {path}:", stats)
    else:
        result = await db.import_from_manifest()
        print("Default manifest import:", result)

    if args.reload:
        info = await db.cache_info()
        print("Cache:", info)


if __name__ == "__main__":
    asyncio.run(main())
