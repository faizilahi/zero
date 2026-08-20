"""Salary parser must never invent compensation."""

from app.processing.salary_parser import parse_salary_text


def test_annual_range():
    parsed = parse_salary_text("Compensation: $175,000–$215,000 plus bonus.")
    assert parsed.salary_status == "disclosed"
    assert parsed.salary_min == 175000
    assert parsed.salary_max == 215000
    assert parsed.salary_mid == 195000


def test_k_suffix_range():
    parsed = parse_salary_text("Salary $150k-$180k")
    assert parsed.salary_status == "disclosed"
    assert parsed.salary_min == 150000
    assert parsed.salary_max == 180000


def test_hourly_c2c():
    parsed = parse_salary_text("C2C $85-$95/hour for a 12 month contract")
    assert parsed.salary_status == "disclosed"
    assert parsed.contract_type == "C2C"
    assert parsed.hourly_rate == 90
    assert parsed.salary_period == "hourly"
    assert parsed.salary_min == 85 * 2080


def test_missing_is_not_disclosed():
    parsed = parse_salary_text("Great benefits. Competitive pay.")
    assert parsed.salary_status == "Not disclosed"
    assert parsed.salary_min is None
    assert parsed.salary_max is None
