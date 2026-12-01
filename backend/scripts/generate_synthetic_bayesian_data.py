"""Generate deterministic, clearly synthetic cases for the Bayesian demo."""
import csv
import random
from pathlib import Path


SEED = 20261123
ROWS = 240
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "synthetic_bayesian_training.csv"


def make_row(rng: random.Random) -> dict[str, str | int]:
    employment = rng.choice(["salaried", "self_employed", "agriculture", "other"])
    income = rng.choice([18000, 30000, 45000, 70000, 100000, 150000])
    loan_amount = rng.choice([50000, 100000, 250000, 500000, 1000000, 2500000])
    purpose = rng.choice(["education", "home", "vehicle", "business", "medical", "personal", "agriculture"])
    loan_count = rng.choice([0, 0, 1, 1, 2, 3])
    emi_band = rng.choice(["low", "low", "moderate", "moderate", "high"])
    ratio = {"low": 0.12, "moderate": 0.32, "high": 0.62}[emi_band]
    monthly_emi = round(income * ratio)
    credit = rng.choice(["good", "good", "thin", "adverse"])
    bank_flow = rng.choice(["positive", "positive", "variable", "negative"])
    documents = rng.choice(["complete", "complete", "pending", "rejected", "missing"])
    income_evidence = rng.choice(["accepted", "accepted", "not_accepted"])
    income_vs_policy = rng.choice(["meets", "meets", "below", "unconfigured"])
    average_balance = rng.choice([5000, 15000, 35000, 80000, 150000])
    negative_months = rng.choice([0, 0, 1, 2, 3, 4])

    # Fictional scenario-label rubric for this synthetic teaching dataset only.
    points = (
        2 * (credit == "adverse")
        + 2 * (emi_band == "high")
        + 2 * (bank_flow == "negative")
        + (income_vs_policy == "below")
        + (documents in {"pending", "rejected", "missing"})
        + (income_evidence != "accepted")
    )
    risk_class = "high" if points >= 3 else "lower"
    return {
        "monthly_income_inr": income,
        "employment_type": employment,
        "loan_amount_inr": loan_amount,
        "loan_purpose": purpose,
        "existing_loan_count": loan_count,
        "monthly_emi_inr": monthly_emi,
        "emi_burden_band": emi_band,
        "credit_history": credit,
        "average_monthly_bank_balance_inr": average_balance,
        "negative_transaction_months": negative_months,
        "bank_cashflow": bank_flow,
        "mandatory_documents": documents,
        "income_evidence": income_evidence,
        "reported_income_vs_policy": income_vs_policy,
        "synthetic_risk_class": risk_class,
    }


def main() -> None:
    rng = random.Random(SEED)
    rows = [make_row(rng) for _ in range(ROWS)]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} synthetic cases to {OUTPUT}")


if __name__ == "__main__":
    main()
