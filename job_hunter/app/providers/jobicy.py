"""Jobicy public remote jobs API."""

from __future__ import annotations

from app.models import RawJob
from app.processing.date_parser import parse_posted_at
from app.processing.normalizer import html_to_text
from app.processing.relevance import is_probably_relevant
from app.providers.base import Provider
from app.providers.http import ProviderHttpError
from app.logging import get_logger

log = get_logger("provider.jobicy")


class JobicyProvider(Provider):
    name = "jobicy"

    def fetch(self) -> list[RawJob]:
        jobs: list[RawJob] = []
        seen: set[str] = set()
        for tag in ("data", "python", "engineering"):
            try:
                payload = self.http.get_json(
                    "https://jobicy.com/api/v2/remote-jobs",
                    params={"tag": tag, "count": 50},
                )
            except ProviderHttpError as exc:
                log.warning("jobicy_failed", tag=tag, error=str(exc))
                continue
            self.http.polite_pause()
            if not payload or not isinstance(payload, dict):
                continue
            for item in payload.get("jobs") or []:
                job_id = str(item.get("id") or item.get("slug") or "")
                if not job_id or job_id in seen:
                    continue
                seen.add(job_id)
                html = item.get("jobDescription") or item.get("description") or ""
                title = item.get("jobTitle") or item.get("title") or ""
                text = html_to_text(html)
                if not is_probably_relevant(title, text):
                    continue
                jobs.append(
                    RawJob(
                        provider=self.name,
                        external_id=job_id,
                        company=item.get("companyName") or "Unknown",
                        title=title,
                        location=item.get("jobGeo") or "Remote",
                        description_html=html,
                        description_text=html_to_text(html),
                        source_url=item.get("url") or item.get("jobUrl") or "",
                        apply_url=item.get("url") or item.get("jobUrl"),
                        posted_at=parse_posted_at(item.get("pubDate") or item.get("date")),
                        employment_type=item.get("jobType"),
                        salary_text=item.get("salary") or item.get("jobSalary"),
                        is_remote_flag=True,
                        raw={"industry": item.get("jobIndustry")},
                    )
                )
        return jobs[: self.settings.search.max_jobs_per_provider]
