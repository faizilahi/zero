"""Shared domain models used across providers, scoring, and storage."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class JobStatus(StrEnum):
    NEW = "NEW"
    REVIEW = "REVIEW"
    INTERESTED = "INTERESTED"
    APPLIED = "APPLIED"
    INTERVIEW = "INTERVIEW"
    REJECTED = "REJECTED"
    OFFER = "OFFER"
    SKIPPED = "SKIPPED"
    EXPIRED = "EXPIRED"


class RecencyBucket(StrEnum):
    HOT = "HOT"
    NEW = "NEW"
    RECENT = "RECENT"
    OLDER = "OLDER"
    STALE = "STALE"
    UNKNOWN = "UNKNOWN"


class RoleCategory(StrEnum):
    DATA_ENGINEERING = "DATA_ENGINEERING"
    ANALYTICS_ENGINEERING = "ANALYTICS_ENGINEERING"
    AI_DATA_ENGINEERING = "AI_DATA_ENGINEERING"
    DATA_PLATFORM = "DATA_PLATFORM"
    DATA_ARCHITECTURE = "DATA_ARCHITECTURE"
    DATA_INTEGRATION = "DATA_INTEGRATION"
    SNOWFLAKE = "SNOWFLAKE"
    DATABRICKS = "DATABRICKS"
    CLOUD_DATA = "CLOUD_DATA"
    MLOPS = "MLOPS"
    GENAI_DATA = "GENAI_DATA"
    OTHER = "OTHER"


class RawJob(BaseModel):
    provider: str
    external_id: str
    company: str
    title: str
    location: str = ""
    description_html: str = ""
    description_text: str = ""
    source_url: str
    apply_url: str | None = None
    posted_at: datetime | None = None
    employment_type: str | None = None
    workplace_type: str | None = None
    department: str | None = None
    salary_text: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str = "USD"
    salary_period: str | None = None
    is_remote_flag: bool | None = None
    raw: dict[str, Any] = Field(default_factory=dict)

    @field_validator("employment_type", "workplace_type", "department", mode="before")
    @classmethod
    def _coerce_optional_str(cls, value: Any) -> str | None:
        if value is None or value == "":
            return None
        if isinstance(value, dict):
            for key in ("label", "name", "id", "value"):
                if value.get(key):
                    return str(value[key])
            return None
        if isinstance(value, list):
            parts = [cls._coerce_optional_str(item) for item in value]
            joined = ", ".join(part for part in parts if part)
            return joined or None
        return str(value)


class CandidateProfile(BaseModel):
    name: str
    years_experience: int
    titles: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    clouds: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)
    warehouses: list[str] = Field(default_factory=list)
    ai_technologies: list[str] = Field(default_factory=list)
    integration_technologies: list[str] = Field(default_factory=list)
    orchestration_technologies: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    work_authorization: str = ""
    location: str = ""
    seniority: list[str] = Field(default_factory=list)
    experience_text: str = ""
    source_resume: str = ""


class ScoredJob(BaseModel):
    fingerprint: str
    provider: str
    external_id: str
    company: str
    title: str
    location: str = ""
    remote_type: str = "unknown"
    remote_confidence: int = 0
    employment_type: str = "unknown"
    salary_min: float | None = None
    salary_max: float | None = None
    salary_mid: float | None = None
    salary_text: str | None = None
    salary_status: str = "Not disclosed"
    salary_period: str | None = None
    hourly_rate: float | None = None
    contract_type: str | None = None
    description: str = ""
    posted_at: datetime | None = None
    recency_bucket: RecencyBucket = RecencyBucket.UNKNOWN
    source: str
    source_url: str
    apply_url: str | None = None
    sources: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)
    preferred_apply_url: str | None = None
    role_category: RoleCategory = RoleCategory.OTHER
    title_relevance: int = 0
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    extracted_skills: list[str] = Field(default_factory=list)
    fit_score: float = 0.0
    technical_score: float = 0.0
    role_score: float = 0.0
    seniority_score: float = 0.0
    resume_similarity: float = 0.0
    compensation_score: float = 0.0
    industry_score: float = 0.0
    recency_score: float = 0.0
    authorization_score: float = 0.0
    why_good_fit: str = ""
    potential_concerns: list[str] = Field(default_factory=list)
    citizenship_requirement: bool = False
    clearance_requirement: str | None = None
    sponsorship_statement: str | None = None
    is_new: bool = True
    is_updated: bool = False
    is_urgent: bool = False
    status: JobStatus = JobStatus.NEW
    is_test_data: bool = False
