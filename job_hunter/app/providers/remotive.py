"""Remotive public remote job API. Queries are generated from config/queries.yaml."""

from __future__ import annotations

from app.config import load_named_yaml
from app.models import RawJob
from app.processing.date_parser import parse_posted_at
from app.processing.normalizer import html_to_text
from app.providers.base import Provider
from app.providers.http import ProviderHttpError
from app.logging import get_logger

log = get_logger("provider.remotive")

SEARCHES = [
    "data engineer",
    "analytics engineer",
    "snowflake",
    "databricks",
    "dbt",
    "data platform",
    "bigquery",
]


class RemotiveProvider(Provider):
    name = "remotive"

    def fetch(self) -> list[RawJob]:
        jobs: list[RawJob] = []
        seen: set[str] = set()
        queries = SEARCHES + [q.replace("remote ", "") for q in (load_named_yaml("queries.yaml").get("queries") or [])][:8]
        for query in dict.fromkeys(queries):
            try:
                payload = self.http.get_json(
                    "https://remotive.com/api/remote-jobs",
                    params={"search": query, "limit": 50},
                )
            except ProviderHttpError as exc:
                log.warning("remotive_failed", query=query, error=str(exc))
                continue
            self.http.polite_pause()
            if not payload or not isinstance(payload, dict):
                continue
            for item in payload.get("jobs") or []:
                job_id = str(item.get("id") or "")
                if not job_id or job_id in seen:
                    continue
                seen.add(job_id)
                html = item.get("description") or ""
                jobs.append(
                    RawJob(
                        provider=self.name,
                        external_id=job_id,
                        company=item.get("company_name") or "Unknown",
                        title=item.get("title") or "",
                        location=item.get("candidate_required_location") or "Remote",
                        description_html=html,
                        description_text=html_to_text(html),
                        source_url=item.get("url") or "",
                        apply_url=item.get("url"),
                        posted_at=parse_posted_at(item.get("publication_date")),
                        employment_type=item.get("job_type"),
                        salary_text=item.get("salary") or None,
                        is_remote_flag=True,
                        raw={"category": item.get("category"), "tags": item.get("tags")},
                    )
                )
        return jobs[: self.settings.search.max_jobs_per_provider]
