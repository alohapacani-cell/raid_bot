"""Per-chat boss respawn timers."""

from __future__ import annotations

from database.base import SQLiteDB
import config


class RespawnsDB(SQLiteDB):
    def __init__(self) -> None:
        super().__init__(config.RESPAWNS_DB)

    async def _migrate(self) -> None:
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS respawns (
                chat_id INTEGER,
                boss TEXT,
                next_spawn TEXT,
                updated_by INTEGER,
                updated_at TEXT,
                PRIMARY KEY (chat_id, boss)
            )
            """
        )
        await self.conn.commit()

    async def set_respawn(
        self,
        chat_id: int,
        boss: str,
        next_spawn: str,
        updated_by: int,
        updated_at: str,
    ) -> None:
        await self.execute(
            """
            INSERT INTO respawns (chat_id, boss, next_spawn, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(chat_id, boss) DO UPDATE SET
                next_spawn=excluded.next_spawn,
                updated_by=excluded.updated_by,
                updated_at=excluded.updated_at
            """,
            (chat_id, boss, next_spawn, updated_by, updated_at),
        )

    async def get(self, chat_id: int, boss: str) -> dict | None:
        row = await self.fetchone(
            "SELECT chat_id, boss, next_spawn, updated_by, updated_at FROM respawns WHERE chat_id=? AND boss=?",
            (chat_id, boss),
        )
        if not row:
            return None
        return {
            "chat_id": row[0],
            "boss": row[1],
            "next_spawn": row[2],
            "updated_by": row[3],
            "updated_at": row[4],
        }

    async def list_chat(self, chat_id: int) -> list[dict]:
        rows = await self.fetchall(
            "SELECT chat_id, boss, next_spawn, updated_by, updated_at FROM respawns WHERE chat_id=?",
            (chat_id,),
        )
        return [
            {
                "chat_id": r[0],
                "boss": r[1],
                "next_spawn": r[2],
                "updated_by": r[3],
                "updated_at": r[4],
            }
            for r in rows
        ]

    async def list_chat_ids(self) -> list[int]:
        rows = await self.fetchall("SELECT DISTINCT chat_id FROM respawns")
        return [int(r[0]) for r in rows]

    async def delete(self, chat_id: int, boss: str) -> None:
        await self.execute(
            "DELETE FROM respawns WHERE chat_id=? AND boss=?",
            (chat_id, boss),
        )
