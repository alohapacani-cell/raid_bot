"""Per-user boss subscriptions."""

from __future__ import annotations

from database.base import SQLiteDB
import config


class SubscriptionsDB(SQLiteDB):
    def __init__(self) -> None:
        super().__init__(config.SUBSCRIPTIONS_DB)

    async def _migrate(self) -> None:
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS subscriptions (
                user_id INTEGER,
                chat_id INTEGER,
                boss TEXT,
                PRIMARY KEY (user_id, chat_id, boss)
            )
            """
        )
        await self.conn.commit()

    async def subscribe(self, user_id: int, chat_id: int, boss: str) -> None:
        await self.execute(
            "INSERT OR IGNORE INTO subscriptions (user_id, chat_id, boss) VALUES (?, ?, ?)",
            (user_id, chat_id, boss),
        )

    async def unsubscribe(self, user_id: int, chat_id: int, boss: str) -> None:
        await self.execute(
            "DELETE FROM subscriptions WHERE user_id=? AND chat_id=? AND boss=?",
            (user_id, chat_id, boss),
        )

    async def is_subscribed(self, user_id: int, chat_id: int, boss: str) -> bool:
        row = await self.fetchone(
            "SELECT 1 FROM subscriptions WHERE user_id=? AND chat_id=? AND boss=?",
            (user_id, chat_id, boss),
        )
        return row is not None

    async def list_user(self, user_id: int, chat_id: int) -> list[str]:
        rows = await self.fetchall(
            "SELECT boss FROM subscriptions WHERE user_id=? AND chat_id=?",
            (user_id, chat_id),
        )
        return [r[0] for r in rows]

    async def subscribers_for_boss(self, chat_id: int, boss: str) -> list[int]:
        rows = await self.fetchall(
            "SELECT user_id FROM subscriptions WHERE chat_id=? AND boss=?",
            (chat_id, boss),
        )
        return [r[0] for r in rows]
