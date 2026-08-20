"""Telegram bot notifications."""

from __future__ import annotations

import httpx

from app.models import ScoredJob
from app.notifications.base import Notifier


class TelegramNotifier(Notifier):
    name = "telegram"

    def configured(self) -> bool:
        env = self.settings.env
        return bool(self.settings.notifications.telegram.enabled and env.telegram_bot_token and env.telegram_chat_id)

    def send(self, subject: str, body: str, jobs: list[ScoredJob], urgent: bool = False) -> None:
        token = self.settings.env.telegram_bot_token
        chat_id = self.settings.env.telegram_chat_id
        chunks = [f"{subject}\n"]
        for job in jobs[:20]:
            apply = job.preferred_apply_url or job.apply_url or job.source_url
            chunks.append(f"{job.fit_score:.0f} | {job.title} @ {job.company}\n{apply}")
        text = "\n\n".join(chunks)[:3900]
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        with httpx.Client(timeout=20) as client:
            response = client.post(url, json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True})
            response.raise_for_status()
