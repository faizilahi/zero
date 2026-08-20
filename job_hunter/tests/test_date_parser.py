"""Posted-at parsing and recency buckets."""

from datetime import datetime, timedelta, timezone

from app.processing.date_parser import parse_posted_at, recency_bucket
from app.models import RecencyBucket


def test_epoch_millis():
    dt = parse_posted_at(1_700_000_000_000)
    assert dt is not None
    assert dt.tzinfo is not None


def test_iso_string():
    dt = parse_posted_at("2026-08-19T12:00:00Z")
    assert dt is not None
    assert dt.year == 2026


def test_buckets(monkeypatch):
    now = datetime(2026, 8, 20, 12, tzinfo=timezone.utc)
    assert recency_bucket(now - timedelta(hours=3), now) == RecencyBucket.HOT
    assert recency_bucket(now - timedelta(days=2), now) == RecencyBucket.NEW
    assert recency_bucket(now - timedelta(days=5), now) == RecencyBucket.RECENT
    assert recency_bucket(now - timedelta(days=10), now) == RecencyBucket.OLDER
    assert recency_bucket(now - timedelta(days=30), now) == RecencyBucket.STALE
