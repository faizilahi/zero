"""Notification adapter contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.config import Settings
from app.models import ScoredJob


class Notifier(ABC):
    name: str

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def configured(self) -> bool:
        return False

    @abstractmethod
    def send(self, subject: str, body: str, jobs: list[ScoredJob], urgent: bool = False) -> None:
        raise NotImplementedError
