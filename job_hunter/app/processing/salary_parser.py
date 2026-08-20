"""Extract compensation without inventing values."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models import RawJob

RANGE = re.compile(
    r"\$?\s*(\d{2,3}(?:,\d{3})?(?:\.\d+)?)\s*([kK])?\s*(?:-|–|—|to)\s*\$?\s*(\d{2,3}(?:,\d{3})?(?:\.\d+)?)\s*([kK])?",
)
SINGLE = re.compile(r"\$\s*(\d{2,3}(?:,\d{3})?(?:\.\d+)?)\s*([kK])?\b")
HOURLY = re.compile(
    r"\$?\s*(\d{2,3}(?:\.\d+)?)\s*(?:-|–|—|to)\s*\$?\s*(\d{2,3}(?:\.\d+)?)\s*(?:/|\s*)?(?:hour|hr|hourly)\b",
    re.I,
)
SINGLE_HOURLY = re.compile(r"\$\s*(\d{2,3}(?:\.\d+)?)\s*(?:/|\s*)?(?:hour|hr|hourly)\b", re.I)
C2C = re.compile(r"\b(c2c|corp[- ]to[- ]corp|w2|contract[- ]to[- ]hire|c2h)\b", re.I)


@dataclass
class SalaryParse:
    salary_min: float | None = None
    salary_max: float | None = None
    salary_mid: float | None = None
    salary_text: str | None = None
    salary_status: str = "Not disclosed"
    salary_period: str | None = None
    hourly_rate: float | None = None
    contract_type: str | None = None


def _to_number(raw: str, k_flag: str | None, assume_thousands: bool = False) -> float:
    value = float(raw.replace(",", ""))
    if k_flag or (assume_thousands and value < 1000):
        value *= 1000
    return value


def parse_salary_text(text: str | None) -> SalaryParse:
    result = SalaryParse()
    blob = text or ""
    if not blob.strip():
        return result

    contract = C2C.search(blob)
    if contract:
        token = contract.group(1).lower()
        if "c2c" in token or "corp" in token:
            result.contract_type = "C2C"
        elif "c2h" in token or "contract-to-hire" in token or "contract to hire" in token:
            result.contract_type = "C2H"
        elif "w2" in token:
            result.contract_type = "W2"

    hourly = HOURLY.search(blob)
    if hourly:
        low = float(hourly.group(1))
        high = float(hourly.group(2))
        result.hourly_rate = (low + high) / 2
        result.salary_min = low * 2080
        result.salary_max = high * 2080
        result.salary_mid = (result.salary_min + result.salary_max) / 2
        result.salary_period = "hourly"
        result.salary_text = hourly.group(0)
        result.salary_status = "disclosed"
        return result

    single_hourly = SINGLE_HOURLY.search(blob)
    if single_hourly:
        rate = float(single_hourly.group(1))
        result.hourly_rate = rate
        result.salary_min = rate * 2080
        result.salary_max = rate * 2080
        result.salary_mid = rate * 2080
        result.salary_period = "hourly"
        result.salary_text = single_hourly.group(0)
        result.salary_status = "disclosed"
        return result

    ranged = RANGE.search(blob)
    if ranged:
        low = _to_number(ranged.group(1), ranged.group(2), assume_thousands=True)
        high = _to_number(ranged.group(3), ranged.group(4) or ranged.group(2), assume_thousands=True)
        if 20000 <= low <= 800000 and 20000 <= high <= 800000 and high >= low:
            result.salary_min = low
            result.salary_max = high
            result.salary_mid = (low + high) / 2
            result.salary_period = "annual"
            result.salary_text = ranged.group(0)
            result.salary_status = "disclosed"
            return result

    single = SINGLE.search(blob)
    if single:
        value = _to_number(single.group(1), single.group(2), assume_thousands=True)
        if 40000 <= value <= 800000:
            result.salary_min = value
            result.salary_max = value
            result.salary_mid = value
            result.salary_period = "annual"
            result.salary_text = single.group(0)
            result.salary_status = "disclosed"
    return result


def parse_job_salary(job: RawJob) -> SalaryParse:
    if job.salary_min and job.salary_max:
        period = (job.salary_period or "annual").lower()
        low, high = job.salary_min, job.salary_max
        hourly = None
        if period in {"hour", "hourly", "hr"}:
            hourly = (low + high) / 2
            low, high = low * 2080, high * 2080
            period = "hourly"
        elif period in {"month", "monthly"}:
            low, high = low * 12, high * 12
            period = "annual"
        parsed = SalaryParse(
            salary_min=low,
            salary_max=high,
            salary_mid=(low + high) / 2,
            salary_text=job.salary_text or f"${low:,.0f}–${high:,.0f}",
            salary_status="disclosed",
            salary_period=period if period != "hour" else "hourly",
            hourly_rate=hourly,
        )
        extra = parse_salary_text(" ".join(filter(None, [job.salary_text, job.description_text[:4000]])))
        parsed.contract_type = extra.contract_type
        return parsed
    blob = " ".join(filter(None, [job.salary_text, job.description_text[:6000], job.title]))
    return parse_salary_text(blob)
