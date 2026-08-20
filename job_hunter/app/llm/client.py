"""Optional LLM adapter. The system runs fully without any API key."""

from __future__ import annotations

from app.config import Settings


class LlmClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.provider = settings.llm.provider
        self.enabled = settings.llm.enabled and self.provider not in {"", "none"}

    def complete(self, prompt: str) -> str | None:
        if not self.enabled:
            return None
        # Intentionally not sending resume text to third parties by default.
        _ = prompt
        return None
