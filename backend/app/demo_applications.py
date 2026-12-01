"""Synthetic loan submissions drawn from the nationwide demo applicant directory."""

from dataclasses import asdict
from datetime import date, timedelta
from functools import lru_cache
from hashlib import sha256

from .staff_directory import demo_applicants


@lru_cache(maxsize=1)
def demo_applications() -> dict[str, dict]:
    scenarios = (
        ("education", 150_000, "Tuition and course materials", 36),
        ("vehicle", 650_000, "Purchase a vehicle for commuting", 48),
        ("business", 1_000_000, "Equipment for a small business", 60),
        ("home", 3_000_000, "Purchase a family home", 180),
        ("home", 6_000_000, "Construction of a family home", 240),
    )
    statuses = ("submitted", "in_review", "information_requested", "on_courier", "on_inspection", "review_completed")
    applicants = list(demo_applicants().values())
    regional_examples = {}
    for applicant in applicants:
        regional_examples.setdefault(applicant.state_code, applicant.email)
    selected = set(regional_examples.values())
    remaining = sorted(
        (applicant.email for applicant in applicants if applicant.email not in selected),
        key=lambda email: sha256(email.encode()).digest(),
    )
    selected.update(remaining[:5_000 - len(selected)])
    records = {}
    for index, applicant in enumerate(applicant for applicant in applicants if applicant.email in selected):
        category, amount, purpose, tenure = scenarios[index % len(scenarios)]
        records[applicant.email] = {
            **asdict(applicant),
            "id": f"CV-{index + 1:05d}",
            "category": category,
            "amount": amount,
            "purpose": purpose,
            "tenure": tenure,
            "status": ("approved" if index < 2_561 else
                       "in_review" if amount < 200_000 and statuses[index % len(statuses)] == "on_inspection"
                       else statuses[index % len(statuses)]),
            "submitted_on": (date(2026, 11, 24) - timedelta(days=index % 90)).isoformat(),
            "address": ", ".join((applicant.subdistrict_name, applicant.district_name, applicant.state_name)),
        }
    return records
