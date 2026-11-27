from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def utcnow() -> datetime:
    return datetime.now(UTC)


def as_utc(dt: datetime) -> datetime:
    """SQLite timezone'siz qaytaradi; hamma vaqt UTC deb hisoblaymiz."""
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def local_day_start_utc(now: datetime | None = None) -> datetime:
    """Mahalliy (Toshkent) kunning boshlanishi, UTC da."""
    tz = ZoneInfo(get_settings().timezone)
    local = (now or utcnow()).astimezone(tz)
    return datetime.combine(local.date(), time.min, tzinfo=tz).astimezone(UTC)


def local_today():
    tz = ZoneInfo(get_settings().timezone)
    return utcnow().astimezone(tz).date()
