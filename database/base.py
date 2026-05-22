"""SQLite connection helpers with migrations."""

from __future__ import annotations

import aiosqlite
from pathlib import Path
from typing import Any


class SQLiteDB:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL")
        await self._migrate()

    async def close(self) -> None:
        if self._conn:
            await self._conn.commit()
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if not self._conn:
            raise RuntimeError("Database not connected")
        return self._conn

    async def _migrate(self) -> None:
        raise NotImplementedError

    async def _ensure_columns(
        self, table: str, columns: dict[str, str]
    ) -> None:
        cursor = await self.conn.execute(f"PRAGMA table_info({table})")
        rows = await cursor.fetchall()
        existing = {r[1] for r in rows}
        for name, col_type in columns.items():
            if name not in existing:
                await self.conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN {name} {col_type}"
                )
        await self.conn.commit()

    async def execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
        await self.conn.execute(sql, params)
        await self.conn.commit()

    async def fetchone(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        cursor = await self.conn.execute(sql, params)
        return await cursor.fetchone()

    async def fetchall(self, sql: str, params: tuple[Any, ...] = ()) -> list[Any]:
        cursor = await self.conn.execute(sql, params)
        return await cursor.fetchall()
