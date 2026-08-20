"""Provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.config import Settings
from app.models import RawJob
from app.providers.http import HttpClient


class Provider(ABC):
    name: str

    def __init__(self, settings: Settings, http: HttpClient) -> None:
        self.settings = settings
        self.http = http

    @abstractmethod
    def fetch(self) -> list[RawJob]:
        raise NotImplementedError
