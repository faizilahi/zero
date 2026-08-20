"""Optional desktop notifications (best-effort, skipped if unsupported)."""

from __future__ import annotations

from app.models import ScoredJob
from app.notifications.base import Notifier


class DesktopNotifier(Notifier):
    name = "desktop"

    def configured(self) -> bool:
        return bool(self.settings.notifications.desktop.enabled)

    def send(self, subject: str, body: str, jobs: list[ScoredJob], urgent: bool = False) -> None:
        try:
            import subprocess

            message = f"{len(jobs)} matching remote jobs"
            subprocess.run(
                ["powershell", "-Command", f"New-BurntToastNotification -Text '{subject}', '{message}'"],
                check=False,
                capture_output=True,
            )
        except Exception:
            return
