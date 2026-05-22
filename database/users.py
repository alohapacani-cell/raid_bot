"""Users and roles storage."""

from __future__ import annotations

from database.base import SQLiteDB
import config


class UsersDB(SQLiteDB):
    def __init__(self) -> None:
        super().__init__(config.USERS_DB)
        self._cache: dict[int, dict] = {}

    async def _migrate(self) -> None:
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                role TEXT DEFAULT 'USER',
                timezone TEXT DEFAULT 'Europe/Moscow'
            )
            """
        )
        await self._ensure_columns("users", {"notify_enabled": "INTEGER DEFAULT 1"})
        await self.conn.commit()

    async def upsert(
        self, user_id: int, username: str | None = None, role: str | None = None
    ) -> None:
        row = await self.get(user_id)
        if row:
            if username:
                await self.execute(
                    "UPDATE users SET username=? WHERE user_id=?",
                    (username, user_id),
                )
        else:
            await self.execute(
                "INSERT INTO users (user_id, username, role, timezone) VALUES (?, ?, 'USER', ?)",
                (user_id, username or "", config.MOSCOW_TZ),
            )
        self._cache.pop(user_id, None)

    async def get(self, user_id: int) -> dict | None:
        if user_id in self._cache:
            return self._cache[user_id]
        row = await self.fetchone(
            "SELECT user_id, username, role, timezone, notify_enabled FROM users WHERE user_id=?",
            (user_id,),
        )
        if not row:
            return None
        data = {
            "user_id": row[0],
            "username": row[1],
            "role": row[2],
            "timezone": row[3],
            "notify_enabled": bool(row[4]) if len(row) > 4 else True,
        }
        self._cache[user_id] = data
        return data

    async def set_role(self, user_id: int, role: str) -> None:
        await self.execute("UPDATE users SET role=? WHERE user_id=?", (role.upper(), user_id))
        self._cache.pop(user_id, None)

    async def set_timezone(self, user_id: int, tz: str) -> None:
        await self.execute("UPDATE users SET timezone=? WHERE user_id=?", (tz, user_id))
        self._cache.pop(user_id, None)

    async def set_notify(self, user_id: int, enabled: bool) -> None:
        await self.execute(
            "UPDATE users SET notify_enabled=? WHERE user_id=?",
            (1 if enabled else 0, user_id),
        )
        self._cache.pop(user_id, None)

    async def list_users(self) -> list[dict]:
        rows = await self.fetchall(
            "SELECT user_id, username, role, timezone FROM users ORDER BY user_id"
        )
        return [
            {"user_id": r[0], "username": r[1], "role": r[2], "timezone": r[3]}
            for r in rows
        ]

    def invalidate_cache(self) -> None:
        self._cache.clear()
