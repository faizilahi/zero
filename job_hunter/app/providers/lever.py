"""Lever public postings API."""

from __future__ import annotations

from app.config import load_named_yaml
from app.models import RawJob
from app.processing.date_parser import parse_posted_at
from app.processing.normalizer import html_to_text
from app.processing.relevance import is_probably_relevant
from app.providers.base import Provider
from app.providers.http import ProviderHttpError
from app.logging import get_logger

log = get_logger("provider.lever")


class LeverProvider(Provider):
    name = "lever"

    def fetch(self) -> list[RawJob]:
        boards = load_named_yaml("companies.yaml").get("lever") or []
        jobs: list[RawJob] = []
        seen: set[str] = set()
        for board in boards:
            token = board.get("token")
            company = board.get("name") or token
            if not token or token in seen:
                continue
            seen.add(token)
            url = f"https://api.lever.co/v0/postings/{token}"
            try:
                payload = self.http.get_json(url, params={"mode": "json"})
            except ProviderHttpError as exc:
                log.warning("lever_board_failed", token=token, error=str(exc))
                continue
            self.http.polite_pause()
            if not payload or not isinstance(payload, list):
                continue
            for item in payload:
                categories = item.get("categories") or {}
                job_id = str(item.get("id") or "")
                if not job_id:
                    continue
                html = item.get("description") or ""
                text = item.get("descriptionPlain") or html_to_text(html)
                salary_text = None
                salary_min = salary_max = None
                salary_range = item.get("salaryRange") if isinstance(item.get("salaryRange"), dict) else {}
                if salary_range:
                    salary_min = salary_range.get("min")
                    salary_max = salary_range.get("max")
                    salary_text = f"{salary_min}-{salary_max} {salary_range.get('currency') or 'USD'}"
                workplace = (item.get("workplaceType") or "").lower() or None
                title = item.get("text") or ""
                if not is_probably_relevant(title, text):
                    continue
                jobs.append(
                    RawJob(
                        provider=self.name,
                        external_id=f"{token}:{job_id}",
                        company=company,
                        title=title,
                        location=categories.get("location") or "",
                        description_html=html,
                        description_text=text,
                        source_url=item.get("hostedUrl") or url,
                        apply_url=item.get("applyUrl") or item.get("hostedUrl"),
                        posted_at=parse_posted_at(item.get("createdAt")),
                        employment_type=categories.get("commitment"),
                        workplace_type=workplace,
                        department=categories.get("team") or categories.get("department"),
                        salary_text=salary_text,
                        salary_min=salary_min,
                        salary_max=salary_max,
                        is_remote_flag=(
                            True
                            if workplace == "remote"
                            else False
                            if workplace in {"hybrid", "onsite", "on-site"}
                            else None
                        ),
                        raw={"board": token, "id": job_id},
                    )
                )
        return jobs[: self.settings.search.max_jobs_per_provider]
