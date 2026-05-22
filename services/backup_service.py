"""Automatic backup of JSON and SQLite data."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import config


class BackupService:
    def __init__(self, interval_hours: int = 24) -> None:
        self.interval_hours = interval_hours
        self._last: datetime | None = None

    async def maybe_backup(self) -> None:
        now = datetime.now()
        if self._last and (now - self._last).total_seconds() < self.interval_hours * 3600:
            return
        await self.run_backup()
        self._last = now

    async def run_backup(self) -> Path:
        config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = config.BACKUP_DIR / stamp
        dest.mkdir(parents=True, exist_ok=True)
        for path in config.DATA_DIR.iterdir():
            if path.is_file():
                shutil.copy2(path, dest / path.name)
        return dest
