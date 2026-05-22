"""Auto-update panel message tracking per chat."""

from __future__ import annotations

from database.base import SQLiteDB
import config


class PanelsDB(SQLiteDB):
    def __init__(self) -> None:
        super().__init__(config.PANELS_DB)

    async def _migrate(self) -> None:
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS panels (
                chat_id INTEGER PRIMARY KEY,
                message_id INTEGER,
                updated_at TEXT
            )
            """
        )
        await self.conn.commit()

    async def get(self, chat_id: int) -> dict | None:
        row = await self.fetchone(
            "SELECT chat_id, message_id, updated_at FROM panels WHERE chat_id=?",
            (chat_id,),
        )
        if not row:
            return None
        return {"chat_id": row[0], "message_id": row[1], "updated_at": row[2]}

    async def set(self, chat_id: int, message_id: int, updated_at: str) -> None:
        await self.execute(
            """
            INSERT INTO panels (chat_id, message_id, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET message_id=excluded.message_id, updated_at=excluded.updated_at
            """,
            (chat_id, message_id, updated_at),
        )

    async def list_all(self) -> list[dict]:
        rows = await self.fetchall("SELECT chat_id, message_id, updated_at FROM panels")
        return [
            {"chat_id": r[0], "message_id": r[1], "updated_at": r[2]} for r in rows
        ]
