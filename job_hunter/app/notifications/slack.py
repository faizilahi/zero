"""Slack incoming webhook notifications."""

from __future__ import annotations

import httpx

from app.models import ScoredJob
from app.notifications.base import Notifier


class SlackNotifier(Notifier):
    name = "slack"

    def configured(self) -> bool:
        return bool(self.settings.notifications.slack.enabled and self.settings.env.slack_webhook_url)

    def send(self, subject: str, body: str, jobs: list[ScoredJob], urgent: bool = False) -> None:
        lines = [subject]
        for job in jobs[:20]:
            apply = job.preferred_apply_url or job.apply_url or job.source_url
            lines.append(f"• *{job.title}* — {job.company} ({job.fit_score:.0f}) {apply}")
        with httpx.Client(timeout=20) as client:
            response = client.post(self.settings.env.slack_webhook_url, json={"text": "\n".join(lines)[:12000]})
            response.raise_for_status()
