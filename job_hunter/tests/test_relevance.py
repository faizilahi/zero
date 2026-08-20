"""Provider-side relevance gate."""

from app.processing.relevance import is_probably_relevant


def test_keeps_snowflake_titles():
    assert is_probably_relevant("Senior Snowflake Data Engineer", "")


def test_drops_marketing_and_cleaning():
    assert not is_probably_relevant("Director, Web Marketing", "Databricks Unity Catalog")
    assert not is_probably_relevant("Cabin Cleaning Agent", "remote united states")
