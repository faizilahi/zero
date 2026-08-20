"""RemoteOK public API. Requires a descriptive User-Agent (already set)."""

from __future__ import annotations

from app.models import RawJob
from app.processing.date_parser import parse_posted_at
from app.processing.normalizer import html_to_text
from app.providers.base import Provider
from app.providers.http import ProviderHttpError
from app.logging import get_logger

log = get_logger("provider.remoteok")

KEYWORDS = {
    "snowflake",
    "databricks",
    "dbt",
    "spark",
    "pyspark",
    "etl",
    "elt",
    "analytics engineer",
    "data engineer",
    "data warehouse",
    "data platform",
    "airflow",
    "kafka",
    "bigquery",
    "redshift",
    "fivetran",
    "lakehouse",
    "cortex",
}


class RemoteOKProvider(Provider):
    name = "remoteok"

    def fetch(self) -> list[RawJob]:
        try:
            payload = self.http.get_json("https://remoteok.com/api")
        except ProviderHttpError as exc:
            log.warning("remoteok_failed", error=str(exc))
            return []
        if not payload or not isinstance(payload, list):
            return []
        jobs: list[RawJob] = []
        for item in payload:
            if not isinstance(item, dict) or "id" not in item:
                continue
            title = str(item.get("position") or item.get("title") or "")
            tags = " ".join(str(t) for t in (item.get("tags") or []))
            blob = f"{title} {tags} {item.get('description') or ''}".lower()
            if not any(keyword in blob for keyword in KEYWORDS):
                continue
            html = item.get("description") or ""
            jobs.append(
                RawJob(
                    provider=self.name,
                    external_id=str(item.get("id")),
                    company=str(item.get("company") or "Unknown"),
                    title=title,
                    location=str(item.get("location") or "Remote"),
                    description_html=html,
                    description_text=html_to_text(html),
                    source_url=str(item.get("url") or item.get("apply_url") or ""),
                    apply_url=str(item.get("apply_url") or item.get("url") or ""),
                    posted_at=parse_posted_at(item.get("date") or item.get("epoch")),
                    salary_min=item.get("salary_min"),
                    salary_max=item.get("salary_max"),
                    is_remote_flag=True,
                    raw={"tags": item.get("tags")},
                )
            )
            if len(jobs) >= self.settings.search.max_jobs_per_provider:
                break
        return jobs
