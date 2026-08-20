"""Project paths and YAML + environment configuration."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class CandidateConfig(BaseModel):
    name: str = "Faiz Elahi"
    country: str = "US"
    location: str = "Princeton, New Jersey"
    timezone: str = "America/New_York"
    sponsorship_required: bool = False
    work_authorization: str = "J-2 EAD / No sponsorship needed"
    years_experience: int = 11
    seniority_targets: list[str] = Field(default_factory=list)
    resume_path: str = "data/resume/faiz_elahi_resume.md"
    profile_path: str = "data/candidate_profile.json"


class SearchConfig(BaseModel):
    remote_only: bool = True
    country: str = "US"
    max_age_days: int = 14
    preferred_age_days: int = 3
    include_contract: bool = True
    include_full_time: bool = True
    include_c2c: bool = True
    include_w2: bool = True
    max_jobs_per_provider: int = 500
    concurrency: int = 6
    request_delay_seconds: float = 0.15


class ScheduleConfig(BaseModel):
    timezone: str = "America/New_York"
    morning: str = "08:00"
    evening: str = "18:00"


class ThresholdsConfig(BaseModel):
    minimum_fit_score: int = 65
    notification_score: int = 72
    urgent_score: int = 93
    remote_confidence: int = 70
    title_relevance: int = 45


class ResultsConfig(BaseModel):
    max_notification_jobs: int = 20
    max_report_jobs: int = 50
    reports_dir: str = "reports"
    database_path: str = "data/jobs.db"


class UrgentConfig(BaseModel):
    enabled: bool = True
    min_fit_score: int = 93
    min_salary: int = 180000
    posted_within_hours: int = 24
    high_c2c_hourly: int = 90


class ProviderToggle(BaseModel):
    enabled: bool = True


class ProvidersConfig(BaseModel):
    greenhouse: ProviderToggle = ProviderToggle()
    lever: ProviderToggle = ProviderToggle()
    ashby: ProviderToggle = ProviderToggle()
    smartrecruiters: ProviderToggle = ProviderToggle()
    remotive: ProviderToggle = ProviderToggle()
    remoteok: ProviderToggle = ProviderToggle()
    jobicy: ProviderToggle = ProviderToggle()


class ChannelToggle(BaseModel):
    enabled: bool = True


class NotificationsConfig(BaseModel):
    email: ChannelToggle = ChannelToggle()
    telegram: ChannelToggle = ChannelToggle()
    slack: ChannelToggle = ChannelToggle()
    discord: ChannelToggle = ChannelToggle()
    desktop: ChannelToggle = ChannelToggle(enabled=False)


class LlmConfig(BaseModel):
    enabled: bool = False
    provider: str = "none"
    max_jobs_to_enrich: int = 25


class EnvSecrets(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    notify_email_to: str | None = None
    smtp_starttls: bool = True

    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    slack_webhook_url: str | None = None
    discord_webhook_url: str | None = None

    llm_provider: str = "none"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-5-haiku-latest"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    http_user_agent: str = "FaizElahiJobHunter/1.0 (+https://github.com/faizilahi; personal job search)"
    http_timeout_seconds: float = 30.0
    database_path: str | None = None


class Settings(BaseModel):
    candidate: CandidateConfig = Field(default_factory=CandidateConfig)
    search: SearchConfig = Field(default_factory=SearchConfig)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)
    thresholds: ThresholdsConfig = Field(default_factory=ThresholdsConfig)
    results: ResultsConfig = Field(default_factory=ResultsConfig)
    urgent: UrgentConfig = Field(default_factory=UrgentConfig)
    providers: ProvidersConfig = Field(default_factory=ProvidersConfig)
    notifications: NotificationsConfig = Field(default_factory=NotificationsConfig)
    llm: LlmConfig = Field(default_factory=LlmConfig)
    env: EnvSecrets = Field(default_factory=EnvSecrets)

    @property
    def root(self) -> Path:
        return PROJECT_ROOT

    def resolve(self, relative: str | Path) -> Path:
        path = Path(relative)
        if path.is_absolute():
            return path
        return self.root / path

    @property
    def db_path(self) -> Path:
        override = self.env.database_path
        return self.resolve(override or self.results.database_path)

    @property
    def resume_path(self) -> Path:
        return self.resolve(self.candidate.resume_path)

    @property
    def profile_path(self) -> Path:
        return self.resolve(self.candidate.profile_path)

    @property
    def reports_dir(self) -> Path:
        return self.resolve(self.results.reports_dir)

    def provider_enabled(self, name: str) -> bool:
        toggle = getattr(self.providers, name, None)
        return bool(toggle and toggle.enabled)


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"YAML root must be a mapping: {path}")
    return data


@lru_cache(maxsize=1)
def get_settings(config_path: str | None = None) -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")
    yaml_path = Path(config_path) if config_path else PROJECT_ROOT / "config.yaml"
    if not yaml_path.is_absolute():
        yaml_path = PROJECT_ROOT / yaml_path
    payload = _load_yaml(yaml_path)
    settings = Settings.model_validate(payload)
    settings.env = EnvSecrets()
    if settings.env.llm_provider and settings.env.llm_provider != "none":
        settings.llm.provider = settings.env.llm_provider
        settings.llm.enabled = True
    return settings


def load_named_yaml(name: str) -> dict[str, Any]:
    return _load_yaml(PROJECT_ROOT / "config" / name)


def reset_settings_cache() -> None:
    get_settings.cache_clear()
