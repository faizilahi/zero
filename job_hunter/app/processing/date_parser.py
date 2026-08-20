"""Posted-at parsing and recency buckets."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import dateparser

from app.models import RecencyBucket


def parse_posted_at(value: object) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, (int, float)):
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp /= 1000.0
        dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    else:
        parsed = dateparser.parse(str(value), settings={"RETURN_AS_TIMEZONE_AWARE": True})
        if parsed is None:
            return None
        dt = parsed
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def recency_bucket(posted_at: datetime | None, now: datetime | None = None) -> RecencyBucket:
    if posted_at is None:
        return RecencyBucket.UNKNOWN
    current = now or datetime.now(timezone.utc)
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    age = current - posted_at
    if age <= timedelta(hours=24):
        return RecencyBucket.HOT
    if age <= timedelta(days=3):
        return RecencyBucket.NEW
    if age <= timedelta(days=7):
        return RecencyBucket.RECENT
    if age <= timedelta(days=14):
        return RecencyBucket.OLDER
    return RecencyBucket.STALE


def recency_score(bucket: RecencyBucket) -> float:
    return {
        RecencyBucket.HOT: 100.0,
        RecencyBucket.NEW: 85.0,
        RecencyBucket.RECENT: 60.0,
        RecencyBucket.OLDER: 30.0,
        RecencyBucket.STALE: 0.0,
        RecencyBucket.UNKNOWN: 40.0,
    }[bucket]


def is_fresh(posted_at: datetime | None, max_age_days: int, now: datetime | None = None) -> bool:
    if posted_at is None:
        return True
    current = now or datetime.now(timezone.utc)
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    return (current - posted_at) <= timedelta(days=max_age_days)
