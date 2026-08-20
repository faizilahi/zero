"""Skill extraction against the weighted catalog."""

from app.config import load_named_yaml
from app.processing.skill_extractor import extract_skills


def test_extracts_tier1_stack():
    catalog = load_named_yaml("skills.yaml")
    text = "We need Snowflake, dbt Core, Python, SQL, Fivetran HVR, and Airflow for ELT CDC pipelines."
    found = {item.lower() for item in extract_skills(text, catalog)}
    assert "snowflake" in found
    assert "python" in found
    assert "sql" in found
    assert "airflow" in found
    assert "elt" in found
    assert "cdc" in found
    assert any("dbt" in item for item in found)
    assert "fivetran" in found or "hvr" in found


def test_does_not_match_random_words():
    catalog = load_named_yaml("skills.yaml")
    found = extract_skills("We need a friendly office dog and a ping pong table.", catalog)
    assert found == []
