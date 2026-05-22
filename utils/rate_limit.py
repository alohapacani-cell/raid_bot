"""Per-user rate limiting and Telegram retry helper."""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict
from typing import Any, Awaitable, Callable, TypeVar

from aiogram.exceptions import TelegramRetryAfter

T = TypeVar("T")


class RateLimiter:
    def __init__(self, cooldown_sec: float = 1.0) -> None:
        self._cooldown = cooldown_sec
        self._last: dict[int, float] = defaultdict(float)

    def allowed(self, user_id: int) -> bool:
        now = time.monotonic()
        if now - self._last[user_id] < self._cooldown:
            return False
        self._last[user_id] = now
        return True


async def with_retry(coro_factory: Callable[[], Awaitable[T]], max_retries: int = 3) -> T:
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            return await coro_factory()
        except TelegramRetryAfter as e:
            last_exc = e
            await asyncio.sleep(e.retry_after + 0.5)
        except Exception as e:
            last_exc = e
            if attempt < max_retries - 1:
                await asyncio.sleep(0.5 * (attempt + 1))
            else:
                raise
    assert last_exc is not None
    raise last_exc
