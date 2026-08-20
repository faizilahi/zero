"""SMTP email notifications."""

from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.models import ScoredJob
from app.notifications.base import Notifier


class EmailNotifier(Notifier):
    name = "email"

    def configured(self) -> bool:
        env = self.settings.env
        return bool(
            self.settings.notifications.email.enabled
            and env.smtp_host
            and env.notify_email_to
            and (env.smtp_from or env.smtp_user)
        )

    def send(self, subject: str, body: str, jobs: list[ScoredJob], urgent: bool = False) -> None:
        env = self.settings.env
        sender = env.smtp_from or env.smtp_user or ""
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = sender
        message["To"] = env.notify_email_to or ""
        html_items = []
        for job in jobs:
            apply = job.preferred_apply_url or job.apply_url or job.source_url
            html_items.append(
                f"<li><b>{job.title}</b> — {job.company} "
                f"(fit {job.fit_score:.0f}) "
                f"<a href='{apply}'>Apply</a></li>"
            )
        html = f"<p>{body.split(chr(10), 1)[0]}</p><ol>{''.join(html_items)}</ol><pre>{body}</pre>"
        message.attach(MIMEText(body, "plain"))
        message.attach(MIMEText(html, "html"))
        with smtplib.SMTP(env.smtp_host or "", env.smtp_port) as smtp:
            if env.smtp_starttls:
                smtp.starttls()
            if env.smtp_user and env.smtp_password:
                smtp.login(env.smtp_user, env.smtp_password)
            smtp.sendmail(sender, [env.notify_email_to], message.as_string())
