"""Ashby public job board API."""

from __future__ import annotations

from app.config import load_named_yaml
from app.models import RawJob
from app.processing.date_parser import parse_posted_at
from app.processing.normalizer import html_to_text
from app.processing.relevance import is_probably_relevant
from app.providers.base import Provider
from app.providers.http import ProviderHttpError
from app.logging import get_logger

log = get_logger("provider.ashby")


def _compensation(item: dict) -> tuple[float | None, float | None, str | None, str | None]:
    comp = item.get("compensation") or {}
    summary = item.get("compensationSummary") or item.get("compensationTierSummary")
    if isinstance(comp, dict) and (comp.get("minValue") or comp.get("maxValue") or comp.get("min") or comp.get("max")):
        low = comp.get("minValue") or comp.get("min")
        high = comp.get("maxValue") or comp.get("max")
        period = (comp.get("interval") or comp.get("period") or "year")
        return low, high, summary, str(period)
    if isinstance(comp, str):
        return None, None, comp, None
    return None, None, summary, None


class AshbyProvider(Provider):
    name = "ashby"

    def fetch(self) -> list[RawJob]:
        boards = load_named_yaml("companies.yaml").get("ashby") or []
        jobs: list[RawJob] = []
        seen: set[str] = set()
        for board in boards:
            token = board.get("token")
            company = board.get("name") or token
            if not token or token in seen:
                continue
            seen.add(token)
            url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"
            try:
                payload = self.http.get_json(url, params={"includeCompensation": "true"})
            except ProviderHttpError as exc:
                log.warning("ashby_board_failed", token=token, error=str(exc))
                continue
            self.http.polite_pause()
            if not payload or not isinstance(payload, dict):
                continue
            for item in payload.get("jobs") or []:
                job_id = str(item.get("id") or "")
                if not job_id:
                    continue
                html = item.get("descriptionHtml") or item.get("description") or ""
                text = item.get("descriptionPlain") or html_to_text(html)
                low, high, salary_text, period = _compensation(item)
                location = item.get("location") or ""
                if item.get("secondaryLocations"):
                    extras = [
                        loc.get("location")
                        for loc in item["secondaryLocations"]
                        if isinstance(loc, dict) and loc.get("location")
                    ]
                    location = ", ".join([location, *extras] if location else extras)
                workplace = (item.get("workplaceType") or "").lower() or None
                is_remote = item.get("isRemote")
                title = item.get("title") or ""
                if not is_probably_relevant(title, text):
                    continue
                jobs.append(
                    RawJob(
                        provider=self.name,
                        external_id=f"{token}:{job_id}",
                        company=company,
                        title=item.get("title") or "",
                        location=location,
                        description_html=html,
                        description_text=text,
                        source_url=item.get("jobUrl") or f"https://jobs.ashbyhq.com/{token}/{job_id}",
                        apply_url=item.get("applyUrl") or item.get("jobUrl"),
                        posted_at=parse_posted_at(item.get("publishedAt") or item.get("publishedDate")),
                        employment_type=item.get("employmentType"),
                        workplace_type=workplace,
                        department=item.get("departmentName") or item.get("teamName"),
                        salary_text=salary_text,
                        salary_min=low,
                        salary_max=high,
                        salary_period=period,
                        is_remote_flag=is_remote if isinstance(is_remote, bool) else None,
                        raw={"board": token, "id": job_id},
                    )
                )
        return jobs[: self.settings.search.max_jobs_per_provider]
