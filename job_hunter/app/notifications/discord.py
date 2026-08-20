"""Discord incoming webhook notifications."""

from __future__ import annotations

import httpx

from app.models import ScoredJob
from app.notifications.base import Notifier


class DiscordNotifier(Notifier):
    name = "discord"

    def configured(self) -> bool:
        return bool(self.settings.notifications.discord.enabled and self.settings.env.discord_webhook_url)

    def send(self, subject: str, body: str, jobs: list[ScoredJob], urgent: bool = False) -> None:
        lines = [subject]
        for job in jobs[:15]:
            apply = job.preferred_apply_url or job.apply_url or job.source_url
            lines.append(f"**{job.title}** — {job.company} ({job.fit_score:.0f})\n{apply}")
        with httpx.Client(timeout=20) as client:
            response = client.post(
                self.settings.env.discord_webhook_url,
                json={"content": "\n\n".join(lines)[:1900]},
            )
            response.raise_for_status()
