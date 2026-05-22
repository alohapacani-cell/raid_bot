"""Scheduled events per chat."""

from __future__ import annotations

from database.base import SQLiteDB
import config


class EventsDB(SQLiteDB):
    def __init__(self) -> None:
        super().__init__(config.EVENTS_DB)

    async def _migrate(self) -> None:
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                title TEXT,
                event_time TEXT,
                created_by INTEGER,
                notified TEXT DEFAULT ''
            )
            """
        )
        await self._ensure_columns("events", {"notified": "TEXT DEFAULT ''"})
        await self.conn.commit()

    async def add(
        self, chat_id: int, title: str, event_time: str, created_by: int
    ) -> int:
        cursor = await self.conn.execute(
            "INSERT INTO events (chat_id, title, event_time, created_by) VALUES (?, ?, ?, ?)",
            (chat_id, title, event_time, created_by),
        )
        await self.conn.commit()
        return cursor.lastrowid or 0

    async def get(self, event_id: int, chat_id: int) -> dict | None:
        row = await self.fetchone(
            "SELECT id, chat_id, title, event_time, created_by, notified FROM events WHERE id=? AND chat_id=?",
            (event_id, chat_id),
        )
        if not row:
            return None
        return {
            "id": row[0],
            "chat_id": row[1],
            "title": row[2],
            "event_time": row[3],
            "created_by": row[4],
            "notified": row[5] or "",
        }

    async def list_chat(self, chat_id: int) -> list[dict]:
        rows = await self.fetchall(
            "SELECT id, chat_id, title, event_time, created_by, notified FROM events WHERE chat_id=? ORDER BY event_time",
            (chat_id,),
        )
        return [
            {
                "id": r[0],
                "chat_id": r[1],
                "title": r[2],
                "event_time": r[3],
                "created_by": r[4],
                "notified": r[5] or "",
            }
            for r in rows
        ]

    async def delete(self, event_id: int, chat_id: int) -> bool:
        row = await self.fetchone(
            "SELECT id FROM events WHERE id=? AND chat_id=?",
            (event_id, chat_id),
        )
        if not row:
            return False
        await self.execute("DELETE FROM events WHERE id=? AND chat_id=?", (event_id, chat_id))
        return True

    async def update_notified(self, event_id: int, notified: str) -> None:
        await self.execute("UPDATE events SET notified=? WHERE id=?", (notified, event_id))

    async def delete_past(self, before_iso: str) -> int:
        cursor = await self.conn.execute(
            "DELETE FROM events WHERE event_time < ?",
            (before_iso,),
        )
        await self.conn.commit()
        return cursor.rowcount
