"""Greenhouse public boards API."""

from __future__ import annotations

from app.config import load_named_yaml
from app.models import RawJob
from app.processing.date_parser import parse_posted_at
from app.processing.normalizer import html_to_text
from app.processing.relevance import is_probably_relevant
from app.providers.base import Provider
from app.providers.http import ProviderHttpError
from app.logging import get_logger

log = get_logger("provider.greenhouse")


class GreenhouseProvider(Provider):
    name = "greenhouse"

    def fetch(self) -> list[RawJob]:
        boards = load_named_yaml("companies.yaml").get("greenhouse") or []
        jobs: list[RawJob] = []
        seen: set[str] = set()
        for board in boards:
            token = board.get("token")
            company = board.get("name") or token
            if not token or token in seen:
                continue
            seen.add(token)
            url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
            try:
                payload = self.http.get_json(url, params={"content": "true"})
            except ProviderHttpError as exc:
                log.warning("greenhouse_board_failed", token=token, error=str(exc))
                continue
            self.http.polite_pause()
            if not payload or not isinstance(payload, dict):
                continue
            for item in payload.get("jobs") or []:
                title = item.get("title") or ""
                location = (item.get("location") or {}).get("name") or ""
                html = item.get("content") or ""
                job_id = str(item.get("id") or item.get("internal_job_id") or "")
                if not job_id:
                    continue
                text = html_to_text(html)
                if not is_probably_relevant(title, text):
                    continue
                jobs.append(
                    RawJob(
                        provider=self.name,
                        external_id=f"{token}:{job_id}",
                        company=item.get("company_name") or company,
                        title=title,
                        location=location,
                        description_html=html,
                        description_text=text,
                        source_url=item.get("absolute_url") or url,
                        apply_url=item.get("absolute_url"),
                        posted_at=parse_posted_at(item.get("first_published") or item.get("updated_at")),
                        department=", ".join(d.get("name") or "" for d in (item.get("departments") or [])),
                        raw={"board": token, "id": job_id},
                    )
                )
        return jobs[: self.settings.search.max_jobs_per_provider]
