"""Title classifier keeps unusual data-platform titles."""

from app.config import load_named_yaml
from app.models import RawJob, RoleCategory
from app.processing.title_classifier import classify_title


def test_unusual_title_with_snowflake_context():
    titles = load_named_yaml("job_titles.yaml")
    negative = load_named_yaml("negative_filters.yaml")
    job = RawJob(
        provider="test",
        external_id="1",
        company="TEST DATA Corp",
        title="Senior Software Engineer — Data Platform",
        source_url="https://example.test/1",
        description_text="You will build Snowflake dbt Spark Python Kafka pipelines and ELT models.",
    )
    category, relevance, _ = classify_title(job, titles, negative)
    assert relevance >= 45
    assert category != RoleCategory.OTHER or relevance >= 45


def test_frontend_is_rejected():
    titles = load_named_yaml("job_titles.yaml")
    negative = load_named_yaml("negative_filters.yaml")
    job = RawJob(
        provider="test",
        external_id="2",
        company="TEST DATA Corp",
        title="Senior Frontend Engineer",
        source_url="https://example.test/2",
        description_text="React TypeScript CSS design system.",
    )
    category, relevance, _ = classify_title(job, titles, negative)
    assert relevance < 20
    assert category == RoleCategory.OTHER
