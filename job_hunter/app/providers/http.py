"""Shared HTTP client with retries. Does not bypass CAPTCHAs or auth walls."""

from __future__ import annotations

import time
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import Settings


class ProviderHttpError(Exception):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class HttpClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client = httpx.Client(
            timeout=settings.env.http_timeout_seconds,
            headers={"User-Agent": settings.env.http_user_agent, "Accept": "application/json"},
            follow_redirects=True,
        )

    def close(self) -> None:
        self._client.close()

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.8, min=1, max=8),
        retry=retry_if_exception_type((httpx.TransportError, ProviderHttpError)),
    )
    def get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        response = self._client.get(url, params=params)
        if response.status_code in {429, 500, 502, 503, 504}:
            raise ProviderHttpError(f"{url} -> {response.status_code}", response.status_code)
        if response.status_code in {401, 403, 404}:
            return None
        if response.status_code >= 400:
            raise ProviderHttpError(f"{url} -> {response.status_code}", response.status_code)
        if "application/json" not in response.headers.get("content-type", "") and not response.text.strip().startswith(("{", "[")):
            return None
        return response.json()

    def polite_pause(self) -> None:
        time.sleep(self.settings.search.request_delay_seconds)
