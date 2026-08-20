"""Duplicate detection across ATS and aggregators."""

from datetime import datetime, timezone

from app.models import ScoredJob
from app.processing.deduplicator import fingerprint, merge_jobs


def _job(**kwargs) -> ScoredJob:
    now = datetime.now(timezone.utc)
    base = dict(
        fingerprint="x",
        provider="greenhouse",
        external_id="1",
        company="Snowflake",
        title="Senior Data Engineer",
        source="greenhouse",
        source_url="https://boards.greenhouse.io/snowflake/jobs/1",
        apply_url="https://boards.greenhouse.io/snowflake/jobs/1",
        description="Build ELT pipelines on Snowflake with dbt and Python.",
        posted_at=now,
        sources=["greenhouse"],
        source_urls=["https://boards.greenhouse.io/snowflake/jobs/1"],
    )
    base.update(kwargs)
    if "fingerprint" not in kwargs:
        base["fingerprint"] = fingerprint(base["company"], base["title"], base.get("location", ""))
    return ScoredJob(**base)


def test_same_company_title_merges_and_prefers_employer_url():
    a = _job()
    b = _job(
        provider="remotive",
        external_id="99",
        source="remotive",
        source_url="https://linkedin.com/jobs/view/99",
        apply_url="https://linkedin.com/jobs/view/99",
        sources=["remotive"],
        source_urls=["https://linkedin.com/jobs/view/99"],
        description="Build ELT pipelines on Snowflake with dbt and Python. Extra.",
    )
    merged, removed = merge_jobs([a, b])
    assert removed == 1
    assert len(merged) == 1
    assert "greenhouse.io" in (merged[0].preferred_apply_url or "")


def test_different_jobs_stay_separate():
    a = _job()
    b = _job(
        company="Databricks",
        title="Staff Data Platform Engineer",
        external_id="2",
        description="Spark and Delta Lake platform work.",
    )
    merged, removed = merge_jobs([a, b])
    assert removed == 0
    assert len(merged) == 2
