"""Moscow-centric timezone conversions."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import config


class TimezoneService:
    _moscow: ZoneInfo | None = None

    @classmethod
    def moscow_tz(cls) -> ZoneInfo:
        if cls._moscow is None:
            try:
                cls._moscow = ZoneInfo(config.MOSCOW_TZ)
            except Exception:
                import pytz

                cls._moscow = pytz.timezone(config.MOSCOW_TZ)  # type: ignore[assignment]
        return cls._moscow

    @property
    def MOSCOW(self) -> ZoneInfo:
        return self.moscow_tz()

    def now_moscow(self) -> datetime:
        return datetime.now(self.MOSCOW)

    def parse_user_timezone(self, text: str) -> str | None:
        t = text.strip().upper().replace(" ", "")
        if t in ("MSK", "MOSCOW", "EUROPE/MOSCOW"):
            return config.MOSCOW_TZ
        m = re.fullmatch(r"UTC([+-]\d{1,2})", t)
        if m:
            offset = int(m.group(1))
            if -12 <= offset <= 14:
                return f"Etc/GMT{-offset}" if offset != 0 else "UTC"
        m = re.fullmatch(r"([+-])(\d{1,2})", t)
        if m:
            sign = 1 if m.group(1) == "+" else -1
            offset = sign * int(m.group(2))
            if -12 <= offset <= 14:
                return f"Etc/GMT{-offset}" if offset != 0 else "UTC"
        try:
            ZoneInfo(text.strip())
            return text.strip()
        except Exception:
            return None

    def to_moscow(self, dt: datetime, from_tz: str) -> datetime:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo(from_tz))
        return dt.astimezone(self.MOSCOW)

    def user_local_to_moscow(
        self, d: int, mo: int, y: int, h: int, mi: int, user_tz: str
    ) -> datetime:
        local = datetime(y, mo, d, h, mi, tzinfo=ZoneInfo(user_tz))
        return local.astimezone(self.MOSCOW)

    def combine_today_time_moscow(self, h: int, mi: int, base: datetime | None = None) -> datetime:
        now = base or self.now_moscow()
        candidate = now.replace(hour=h, minute=mi, second=0, microsecond=0)
        if candidate <= now:
            candidate += timedelta(days=1)
        return candidate

    def parse_iso(self, iso: str) -> datetime:
        return datetime.fromisoformat(iso).astimezone(self.MOSCOW)

    def to_iso(self, dt: datetime) -> str:
        return dt.astimezone(self.MOSCOW).isoformat()

    def format_for_user(self, dt: datetime, user_tz: str | None = None) -> str:
        tz = ZoneInfo(user_tz or config.MOSCOW_TZ)
        local = dt.astimezone(tz)
        return local.strftime("%d.%m %H:%M")

    def format_full(self, dt: datetime, user_tz: str | None = None) -> str:
        tz = ZoneInfo(user_tz or config.MOSCOW_TZ)
        return dt.astimezone(tz).strftime("%d.%m.%Y %H:%M")
