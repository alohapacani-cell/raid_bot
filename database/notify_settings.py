"""Per-chat wave window settings."""

from __future__ import annotations

from database.base import SQLiteDB
import config


class NotifySettingsDB(SQLiteDB):
    """Stores wave window minutes per chat."""

    def __init__(self) -> None:
        super().__init__(config.NOTIFY_SETTINGS_DB)

    async def _migrate(self) -> None:
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_wave (
                chat_id INTEGER PRIMARY KEY,
                wave_minutes INTEGER DEFAULT 5
            )
            """
        )
        await self.conn.commit()

    async def get_wave_minutes(self, chat_id: int) -> int:
        row = await self.fetchone(
            "SELECT wave_minutes FROM chat_wave WHERE chat_id=?",
            (chat_id,),
        )
        return row[0] if row else config.WAVE_DEFAULT_MINUTES

    async def set_wave_minutes(self, chat_id: int, minutes: int) -> None:
        await self.execute(
            """
            INSERT INTO chat_wave (chat_id, wave_minutes) VALUES (?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET wave_minutes=excluded.wave_minutes
            """,
            (chat_id, minutes),
        )
