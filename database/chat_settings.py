"""Placeholder for future per-chat settings."""

from __future__ import annotations

from database.base import SQLiteDB
import config


class ChatSettingsDB(SQLiteDB):
    def __init__(self) -> None:
        super().__init__(config.CHAT_SETTINGS_DB)

    async def _migrate(self) -> None:
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_settings (
                chat_id INTEGER PRIMARY KEY,
                data TEXT DEFAULT '{}'
            )
            """
        )
        await self.conn.commit()
