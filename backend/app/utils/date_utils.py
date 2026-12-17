"""Calendar helpers used by API and future scheduling services."""

import calendar
from datetime import date, datetime, time, timezone


def month_dates(year: int, month: int) -> list[date]:
    """Return every calendar date in a requested month."""
    day_count = calendar.monthrange(year, month)[1]
    return [date(year, month, day) for day in range(1, day_count + 1)]


def to_mongo_compatible(value):
    """Recursively convert Python dates to BSON-compatible UTC datetimes."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, time.min, tzinfo=timezone.utc)
    if isinstance(value, time):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: to_mongo_compatible(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_mongo_compatible(item) for item in value]
    return value
