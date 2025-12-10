from datetime import datetime, timezone


def parse_dt_naive(value: str) -> datetime:
    """Парсит ISO дату и возвращает naive datetime в UTC."""
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt
