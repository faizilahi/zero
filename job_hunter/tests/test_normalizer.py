"""Job normalization helpers."""

from app.models import RawJob
from app.processing.normalizer import html_to_text, normalize_company, normalize_job, normalize_title


def test_html_to_text_unescapes():
    text = html_to_text("&lt;p&gt;Snowflake and dbt&lt;/p&gt;")
    assert "Snowflake and dbt" in text
    assert "<p>" not in text


def test_normalize_company_strips_suffix():
    assert normalize_company("Snowflake Inc.") == "snowflake"


def test_normalize_job_fills_apply_url_and_text():
    job = RawJob(
        provider="test",
        external_id="1",
        company="  TEST DATA Corp  ",
        title=" Senior Data Engineer ",
        source_url="https://example.test/jobs/1",
        description_html="<p>Python &amp; SQL</p>",
        employment_type={"id": "permanent", "label": "Full-time"},
    )
    out = normalize_job(job)
    assert out.apply_url == job.source_url
    assert "Python" in out.description_text
    assert out.company == "TEST DATA Corp"
    assert normalize_title(out.title) == "senior data engineer"
    assert out.employment_type == "Full-time"


def test_employment_type_list_is_coerced():
    job = RawJob(
        provider="test",
        external_id="2",
        company="TEST DATA Corp",
        title="Analytics Engineer",
        source_url="https://example.test/jobs/2",
        employment_type=["Full-Time"],
    )
    assert job.employment_type == "Full-Time"
