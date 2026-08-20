"""SmartRecruiters public postings API (paginated)."""

from __future__ import annotations

from app.config import load_named_yaml
from app.models import RawJob
from app.processing.date_parser import parse_posted_at
from app.processing.normalizer import html_to_text
from app.processing.relevance import is_probably_relevant
from app.providers.base import Provider
from app.providers.http import ProviderHttpError
from app.logging import get_logger

log = get_logger("provider.smartrecruiters")


class SmartRecruitersProvider(Provider):
    name = "smartrecruiters"

    def fetch(self) -> list[RawJob]:
        boards = load_named_yaml("companies.yaml").get("smartrecruiters") or []
        jobs: list[RawJob] = []
        seen: set[str] = set()
        for board in boards:
            token = board.get("token")
            company = board.get("name") or token
            if not token or token in seen:
                continue
            seen.add(token)
            offset = 0
            try:
                while True:
                    url = f"https://api.smartrecruiters.com/v1/companies/{token}/postings"
                    payload = self.http.get_json(url, params={"limit": 100, "offset": offset})
                    self.http.polite_pause()
                    if not payload or not isinstance(payload, dict):
                        break
                    content = payload.get("content") or []
                    if not content:
                        break
                    for item in content:
                        job_id = str(item.get("id") or "")
                        if not job_id:
                            continue
                        location_obj = item.get("location") or {}
                        location = ", ".join(
                            filter(
                                None,
                                [
                                    location_obj.get("city"),
                                    location_obj.get("region"),
                                    location_obj.get("countryCode") or location_obj.get("country"),
                                ],
                            )
                        )
                        remote = False
                        if (item.get("location") or {}).get("remote") or item.get("typeOfEmployment") == "remote":
                            remote = True
                        if "REMOTE" in (location or "").upper():
                            remote = True
                        html = item.get("jobAd", {}).get("sections", {}).get("jobDescription", {}).get("text") or ""
                        title = item.get("name") or ""
                        text = html_to_text(html) or title
                        if not is_probably_relevant(title, text):
                            continue
                        jobs.append(
                            RawJob(
                                provider=self.name,
                                external_id=f"{token}:{job_id}",
                                company=company,
                                title=title,
                                location=location,
                                description_html=html,
                                description_text=text,
                                source_url=item.get("ref") or f"https://jobs.smartrecruiters.com/{token}/{job_id}",
                                apply_url=item.get("ref"),
                                posted_at=parse_posted_at(item.get("releasedDate") or item.get("createdOn")),
                                employment_type=item.get("typeOfEmployment"),
                                department=(item.get("department") or {}).get("label"),
                                is_remote_flag=remote or None,
                                raw={"board": token, "id": job_id},
                            )
                        )
                    if len(content) < 100:
                        break
                    offset += 100
            except ProviderHttpError as exc:
                log.warning("smartrecruiters_board_failed", token=token, error=str(exc))
                continue
        return jobs[: self.settings.search.max_jobs_per_provider]
