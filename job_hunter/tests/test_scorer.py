"""Fit scoring for representative TEST DATA jobs."""

from datetime import datetime, timezone

from app.config import get_settings
from app.models import CandidateProfile, RawJob
from app.scoring.scorer import rank_jobs, score_job


def _profile() -> CandidateProfile:
    return CandidateProfile(
        name="Faiz Elahi",
        years_experience=11,
        titles=["AI Data Engineer", "Analytics Engineer", "Senior Data Engineer"],
        skills=[
            "Snowflake",
            "dbt",
            "dbt Core",
            "Python",
            "SQL",
            "Fivetran",
            "HVR",
            "Airflow",
            "Data Engineering",
            "ELT",
            "CDC",
            "Databricks",
            "PySpark",
            "Snowflake Cortex AI",
            "RAG",
        ],
        warehouses=["Snowflake", "Databricks", "BigQuery"],
        industries=["healthcare", "retail"],
        experience_text="Snowflake dbt Python SQL Fivetran HVR Airflow Cortex healthcare ELT CDC",
        work_authorization="J-2 EAD / No sponsorship needed",
        location="Princeton, New Jersey",
        seniority=["Senior", "Lead", "Staff", "Principal"],
    )


def _raw(**kwargs) -> RawJob:
    base = dict(
        provider="test",
        external_id="td-1",
        company="TEST DATA Corp",
        title="Senior Snowflake Data Engineer",
        location="Remote — United States",
        description_text=(
            "TEST DATA. Remote United States Senior Snowflake Data Engineer. "
            "Snowflake, dbt, Python, SQL, Fivetran, Airflow. "
            "Must be authorized to work in the U.S. without sponsorship. "
            "Compensation $175,000-$215,000."
        ),
        source_url="https://example.test/jobs/td-1",
        apply_url="https://example.test/jobs/td-1",
        posted_at=datetime.now(timezone.utc),
        workplace_type="remote",
        is_remote_flag=True,
        salary_text="$175,000-$215,000",
    )
    base.update(kwargs)
    return RawJob(**base)


def test_snowflake_dbt_stack_scores_very_high():
    settings = get_settings()
    scored = score_job(_raw(), _profile(), settings)
    assert scored is not None
    assert scored.fit_score >= 80
    assert "Snowflake" in scored.matching_skills
    assert scored.salary_status == "disclosed"
    assert scored.remote_confidence >= 70


def test_hybrid_is_dropped():
    settings = get_settings()
    job = _raw(
        location="New York, NY",
        workplace_type="hybrid",
        is_remote_flag=False,
        description_text="TEST DATA. Hybrid, 4 days in office in NYC. Data engineer.",
    )
    assert score_job(job, _profile(), settings) is None


def test_rank_orders_by_fit_then_pay():
    settings = get_settings()
    high = score_job(_raw(external_id="a"), _profile(), settings)
    lower = score_job(
        _raw(
            external_id="b",
            title="Senior Data Engineer",
            salary_text="Not listed",
            description_text=(
                "TEST DATA. Remote United States data engineer using Python and SQL on Snowflake."
            ),
        ),
        _profile(),
        settings,
    )
    assert high and lower
    ranked = rank_jobs([lower, high])
    assert ranked[0].external_id == high.external_id
