"""Provider registry. One failing provider never stops the run."""

from __future__ import annotations

from app.config import Settings
from app.models import RawJob
from app.providers.ashby import AshbyProvider
from app.providers.base import Provider
from app.providers.greenhouse import GreenhouseProvider
from app.providers.http import HttpClient
from app.providers.jobicy import JobicyProvider
from app.providers.lever import LeverProvider
from app.providers.remoteok import RemoteOKProvider
from app.providers.remotive import RemotiveProvider
from app.providers.smartrecruiters import SmartRecruitersProvider
from app.logging import get_logger

log = get_logger("providers")

PROVIDER_CLASSES: dict[str, type[Provider]] = {
    "greenhouse": GreenhouseProvider,
    "lever": LeverProvider,
    "ashby": AshbyProvider,
    "smartrecruiters": SmartRecruitersProvider,
    "remotive": RemotiveProvider,
    "remoteok": RemoteOKProvider,
    "jobicy": JobicyProvider,
}


def enabled_providers(settings: Settings, only: str | None = None) -> list[str]:
    names = [only] if only else list(PROVIDER_CLASSES)
    return [name for name in names if settings.provider_enabled(name) and name in PROVIDER_CLASSES]


def fetch_all(settings: Settings, only: str | None = None) -> tuple[list[RawJob], dict[str, dict]]:
    http = HttpClient(settings)
    jobs: list[RawJob] = []
    stats: dict[str, dict] = {}
    try:
        for name in enabled_providers(settings, only):
            provider = PROVIDER_CLASSES[name](settings, http)
            try:
                found = provider.fetch()
                stats[name] = {"status": "ok", "jobs": len(found), "error": None}
                jobs.extend(found)
                log.info("provider_ok", provider=name, jobs=len(found))
            except Exception as exc:  # noqa: BLE001 - isolate provider failures
                stats[name] = {"status": "failed", "jobs": 0, "error": str(exc)}
                log.warning("provider_failed", provider=name, error=str(exc))
    finally:
        http.close()
    return jobs, stats
