from datetime import datetime, timezone


def utcnow() -> datetime:
    """Naive UTC datetime to match SQLAlchemy `DateTime` columns.

    Using `datetime.utcnow()` is deprecated in Python 3.12+. We keep the
    columns naive (no tzinfo) for backward compatibility with existing rows.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
