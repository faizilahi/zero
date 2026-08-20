"""Aggregate remote job boards (Remotive, RemoteOK, Jobicy)."""

from __future__ import annotations

from app.models import RawJob
from app.providers.base import Provider
from app.providers.jobicy import JobicyProvider
from app.providers.remoteok import RemoteOKProvider
from app.providers.remotive import RemotiveProvider


class RemoteBoardsProvider(Provider):
    name = "remote_boards"

    def fetch(self) -> list[RawJob]:
        jobs: list[RawJob] = []
        for cls in (RemotiveProvider, RemoteOKProvider, JobicyProvider):
            jobs.extend(cls(self.settings, self.http).fetch())
        return jobs
