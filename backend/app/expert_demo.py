from functools import lru_cache
from types import SimpleNamespace

from scripts.run_uci_credit_approval_experiment import run

from .assessment import assess_evidence
from .config import ROOT


@lru_cache(maxsize=1)
def credit_approval_benchmark() -> dict:
    return run(ROOT / "backend" / "data" / "crx.data")


def expert_demo(proof_accepted: bool) -> dict:
    application = SimpleNamespace(
        loan_category="education", purpose="Tuition", requested_amount=250000,
        tenure_months=36, monthly_income=45000, employment_type="salaried",
        status="in_review", document_context={"purpose_type": "domestic"},
    )
    policy = SimpleNamespace(minimum_monthly_income=30000, loan_category="education", version=1)
    requirements = [{"id": "admission", "label": "Admission letter", "classification": "mandatory"}]
    documents = [SimpleNamespace(
        document_type="admission", review_status="accepted", version_number=1, id="demo-admission",
    )] if proof_accepted else []
    assessment = assess_evidence(application, requirements, documents, policy)
    return {
        "result": assessment["result"],
        "fired_rules": assessment["fired_rules"],
        "bayesian_risk": assessment["bayesian_risk"],
        "benchmark": credit_approval_benchmark(),
    }
