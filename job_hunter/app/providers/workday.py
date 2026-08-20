"""Workday public career pages.

Workday boards require a tenant + datacenter + site and a POST to
`/wday/cxs/{tenant}/{site}/jobs`. This provider is a Phase 2 stub: it does
not scrape behind authentication or anti-bot pages. Add board URLs to
config/companies.yaml under `workday:` when you are ready.
"""

from __future__ import annotations

from app.models import RawJob
from app.providers.base import Provider
from app.logging import get_logger

log = get_logger("provider.workday")


class WorkdayProvider(Provider):
    name = "workday"

    def fetch(self) -> list[RawJob]:
        log.info("workday_skipped", reason="Phase 2 — requires explicit tenant/site URLs; not scraped in Phase 1")
        return []
