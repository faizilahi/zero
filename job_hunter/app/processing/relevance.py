"""Cheap relevance gate used by providers so large ATS boards are not truncated on unrelated roles."""

from __future__ import annotations

import re
from functools import lru_cache

from app.config import load_named_yaml

STRONG = (
    "data engineer",
    "analytics engineer",
    "data platform",
    "data warehouse",
    "data architect",
    "snowflake",
    "databricks",
    "dbt",
    "bigquery",
    "redshift",
    "synapse",
    "fabric",
    "lakehouse",
    "elt",
    "etl",
    "fivetran",
    "airflow",
    "spark",
    "pyspark",
    "kafka",
    "cortex",
    "mlops",
    "data integration",
    "data pipeline",
    "ai data",
    "genai",
    "rag engineer",
)


@lru_cache(maxsize=1)
def _reject_title_patterns() -> tuple[str, ...]:
    return tuple(load_named_yaml("negative_filters.yaml").get("reject_title_patterns") or [])


def is_probably_relevant(title: str, description: str = "") -> bool:
    title_l = (title or "").lower()
    for pattern in _reject_title_patterns():
        if re.search(rf"\b{re.escape(pattern)}\b", title_l):
            return False
    blob = f"{title_l} {(description or '')[:2000].lower()}"
    return any(token in blob for token in STRONG)
