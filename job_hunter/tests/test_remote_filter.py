"""Remote classification tests. Fixtures are TEST DATA, not real jobs."""

from app.models import RawJob
from app.processing.remote_filter import classify_remote


def _job(**kwargs) -> RawJob:
    base = {
        "provider": "test",
        "external_id": "test-1",
        "company": "TEST DATA Corp",
        "title": "Senior Data Engineer",
        "source_url": "https://example.test/jobs/1",
    }
    base.update(kwargs)
    return RawJob(**base)


def test_explicit_remote_united_states():
    job = _job(
        location="Remote — United States",
        workplace_type="remote",
        description_text="Fully remote within the United States.",
        is_remote_flag=True,
    )
    score, label = classify_remote(job)
    assert score >= 90
    assert "remote" in label


def test_hybrid_is_rejected():
    job = _job(
        location="New York, NY",
        workplace_type="hybrid",
        description_text="Hybrid role, 3 days a week in the office. Must commute regularly.",
        is_remote_flag=False,
    )
    score, label = classify_remote(job)
    assert score == 0
    assert "hybrid" in label or "on-site" in label


def test_canada_only_remote_rejected():
    job = _job(
        location="Remote - Canada",
        description_text="Remote Canada only. Candidates in Canada.",
        is_remote_flag=True,
    )
    score, _label = classify_remote(job)
    assert score == 0


def test_unclear_remote_is_flagged_not_claimed():
    job = _job(
        location="Remote",
        description_text="This role is remote. Location not otherwise specified.",
        is_remote_flag=True,
    )
    score, label = classify_remote(job)
    assert score < 70
    assert "unclear" in label or "global" in label
