"""Build explainable application facts and evaluate the CrediVault rule base."""
from collections.abc import Iterable

from .bayesian import assess_application_risk
from .expert_system import Rule, forward_chain


RULE_SET_VERSION = "forward-chaining-v1"
REVIEW_ACTIONS = {
    "mandatory_documents": "Request the missing mandatory proofs.",
    "replacement_documents": "Request replacements for proofs that failed review.",
    "document_review": "Review the mandatory proofs awaiting verification.",
    "income_evidence": "Verify the reported income against accepted supporting evidence.",
    "credit_information": "Confirm whether verified credit information is available through an authorized process.",
}
INCOME_EVIDENCE_TYPES = {
    "salary_slips", "income", "income_tax", "business_finances", "pension_proof",
    "farm_income", "coapplicant_income", "business_existence", "bank_statements",
}

RULES = (
    Rule("DOC-REJECTED", "Mandatory proof needs replacement", (("has_mandatory_rejected", True),),
         "document_state", "replacement_requested", 110,
         "At least one current mandatory proof was rejected by staff."),
    Rule("DOC-MISSING", "Mandatory proof is missing", (("has_mandatory_missing", True),),
         "document_state", "missing", 100,
         "At least one mandatory proof has not been uploaded."),
    Rule("DOC-PENDING", "Mandatory proof is awaiting review", (("has_mandatory_pending", True),),
         "document_state", "pending", 90,
         "At least one current mandatory proof is awaiting staff review."),
    Rule("DOC-COMPLETE", "Mandatory proof set is reviewed", (("mandatory_documents_complete", True),),
         "document_state", "complete", 10,
         "Every generated mandatory proof has a current accepted file."),
    Rule("POLICY-MISSING", "Income policy is not configured", (("policy_configured", False),),
         "income_state", "awaiting_policy", 30,
         "No administrator-configured income threshold exists for this category."),
    Rule("INCOME-BELOW", "Reported income is below the configured threshold",
         (("policy_configured", True), ("income_threshold_met", False)),
         "income_state", "below_threshold", 60,
         "Self-reported monthly income is below the configured threshold; this is not an automated rejection."),
    Rule("INCOME-THRESHOLD-MET", "Reported income meets the configured threshold",
         (("policy_configured", True), ("income_threshold_met", True)),
         "income_state", "threshold_met", 50,
         "Self-reported monthly income meets the configured threshold; supporting evidence still needs review."),
    Rule("APP-INCOMPLETE", "Application details are incomplete", (("application_details_complete", False),),
         "application_state", "incomplete", 80,
         "One or more core application details are missing."),
    Rule("APP-COMPLETE", "Application details are present", (("application_details_complete", True),),
         "application_state", "complete", 10,
         "Core application fields are present in the submitted record."),
    Rule("REC-APP-INCOMPLETE", "Request missing application details",
         (("application_state", "incomplete"),), "recommendation", "Additional application information required", 120,
         "Complete the missing application details before assessment.", "recommendation"),
    Rule("REC-REPLACEMENT", "Request replacement mandatory proof",
         (("document_state", "replacement_requested"),), "recommendation", "Replacement document required", 110,
         "Staff should review the replacement before continuing.", "recommendation"),
    Rule("REC-MISSING-DOCS", "Request missing mandatory proofs",
         (("document_state", "missing"),), "recommendation", "Additional documents required", 100,
         "The applicant needs to upload the missing mandatory proofs.", "recommendation"),
    Rule("REC-PENDING-DOCS", "Wait for mandatory proof review",
         (("document_state", "pending"),), "recommendation", "Document verification pending", 90,
         "A staff member needs to review the pending mandatory proofs.", "recommendation"),
    Rule("REC-INCOME-BELOW", "Review the configured income threshold check",
         (("income_state", "below_threshold"),), "recommendation", "Manual review: reported income is below configured threshold", 70,
         "This policy check is informational and must be considered by an authorized human reviewer.", "recommendation"),
    Rule("REC-POLICY-MISSING", "Use manual review while policy is missing",
         (("income_state", "awaiting_policy"),), "recommendation", "Manual review required: income policy is not configured", 60,
         "No applicable income threshold is configured, so eligibility remains undetermined.", "recommendation"),
    Rule("REC-READY-OFFICER", "Refer a complete evidence set for officer decision",
         (("document_state", "complete"), ("income_state", "threshold_met"), ("income_evidence_accepted", True)),
         "recommendation", "Ready for officer review", 40,
         "The recorded mandatory proofs and threshold check are ready for human assessment; this is not an approval.", "recommendation"),
    Rule("REC-MANUAL", "Keep the case under human review",
         (("application_exists", True),), "recommendation", "Manual review required", 1,
         "The system does not make a lending decision.", "recommendation"),
)


def _latest_documents(documents: Iterable) -> dict[str, object]:
    latest: dict[str, object] = {}
    for document in documents:
        document_type = getattr(document, "document_type", None)
        if not document_type:
            continue
        previous = latest.get(document_type)
        if previous is None or (
            getattr(document, "version_number", 1), getattr(document, "created_at", None), getattr(document, "id", "")
        ) > (
            getattr(previous, "version_number", 1), getattr(previous, "created_at", None), getattr(previous, "id", "")
        ):
            latest[document_type] = document
    return latest


def build_credimate_report(application, requirements, latest_documents, missing_information) -> dict:
    labels = {item["id"]: item["label"] for item in requirements}
    return {
        "application": {
            "loan_category": application.loan_category,
            "purpose": application.purpose,
            "requested_amount": application.requested_amount,
            "tenure_months": application.tenure_months,
            "reported_monthly_income": application.monthly_income,
            "employment_type": application.employment_type,
            "status": application.status,
            "document_context": application.document_context or {},
        },
        "documents": [
            {"label": labels.get(proof, proof.replace("_", " ")), "review_status": doc.review_status,
             "version": doc.version_number}
            for proof, doc in sorted(latest_documents.items())
        ],
        "next_actions": [
            {"action": REVIEW_ACTIONS[item["type"]], "evidence": item["items"]}
            for item in missing_information
        ],
    }


def assess_evidence(
    application,
    requirements: Iterable[dict],
    documents: Iterable,
    policy=None,
    document_policy_version: int = 0,
    what_if_income: int | None = None,
    what_if_evidence: dict[str, str] | None = None,
    *,
    include_report: bool = False,
) -> dict:
    """Run the expert rules against an application without inferring absent facts."""
    requirements = list(requirements)
    latest_documents = _latest_documents(documents)
    required = [item for item in requirements if item["classification"] == "mandatory"]
    missing = [item for item in required if item["id"] not in latest_documents]
    rejected = [item for item in required if item["id"] in latest_documents and latest_documents[item["id"]].review_status == "rejected"]
    pending = [item for item in required if item["id"] in latest_documents and latest_documents[item["id"]].review_status == "pending"]
    mandatory_complete = not missing and not rejected and not pending

    monthly_income = what_if_income if what_if_income is not None else application.monthly_income
    policy_configured = policy is not None
    income_threshold_met = bool(policy_configured and monthly_income >= policy.minimum_monthly_income)
    income_evidence_accepted = any(
        document_type in INCOME_EVIDENCE_TYPES and document.review_status == "accepted"
        for document_type, document in latest_documents.items()
    )
    details_complete = bool(
        application.loan_category and application.purpose and application.requested_amount
        and application.tenure_months and application.monthly_income is not None
    )
    facts = {
        "application_exists": True,
        "application_details_complete": details_complete,
        "has_mandatory_missing": bool(missing),
        "has_mandatory_rejected": bool(rejected),
        "has_mandatory_pending": bool(pending),
        "mandatory_documents_complete": mandatory_complete,
        "policy_configured": policy_configured,
        "income_threshold_met": income_threshold_met,
        "income_evidence_accepted": income_evidence_accepted,
    }
    inference = forward_chain(facts, RULES)
    facts = inference["facts"]
    fired_rules = inference["fired_rules"]

    document_state = facts.get("document_state", "missing")
    bayesian_document_state = {
        "replacement_requested": "rejected",
        "missing": "missing",
        "pending": "pending",
        "complete": "complete",
    }.get(document_state, "missing")
    # A missing policy or an unreviewed proof is an evidence gap, not observed credit risk.
    # Do not display a probability until these recorded inputs are verified.
    bayesian_risk = (
        assess_application_risk(
            getattr(application, "employment_type", "other"),
            "meets" if income_threshold_met else "below",
            bayesian_document_state,
            "accepted",
            extra_evidence=what_if_evidence,
        ) if mandatory_complete and policy_configured and income_evidence_accepted else None
    )

    document_status = {
        "replacement_requested": "Replacement requested",
        "missing": "Mandatory proofs missing",
        "pending": "Mandatory proofs awaiting review",
        "complete": "Mandatory proofs accepted",
    }.get(facts.get("document_state"), "Not assessed")
    if policy is None:
        income_status = "Awaiting policy"
        income_reason = "No category threshold is configured. The system cannot assess this policy factor."
    elif income_threshold_met:
        income_status = "Reported threshold met"
        income_reason = f"Self-reported monthly income is ₹{monthly_income:,}; configured threshold is ₹{policy.minimum_monthly_income:,}. Income evidence is not inferred from this value."
    else:
        income_status = "Reported threshold below"
        income_reason = f"Self-reported monthly income is ₹{monthly_income:,}; configured threshold is ₹{policy.minimum_monthly_income:,}. This is not an automated rejection."

    missing_information = []
    if missing:
        missing_information.append({"type": "mandatory_documents", "items": [item["label"] for item in missing]})
    if rejected:
        missing_information.append({"type": "replacement_documents", "items": [item["label"] for item in rejected]})
    if pending:
        missing_information.append({"type": "document_review", "items": [item["label"] for item in pending]})
    if not income_evidence_accepted:
        missing_information.append({"type": "income_evidence", "items": ["Accepted income evidence has not been recorded."]})
    missing_information.append({"type": "credit_information", "items": ["Verified credit-history information is unavailable."]})

    version = f"{RULE_SET_VERSION};documents-v{document_policy_version}"
    if policy is not None:
        version += f";income-{policy.loan_category}-v{policy.version}"
    return {
        "rule_set_version": version,
        "result": facts.get("recommendation", "Manual review required"),
        "checks": [
            {"name": "Application details", "status": "Provided" if details_complete else "Incomplete",
             "reason": "Core loan amount, purpose, term and reported income fields are present." if details_complete else "Complete missing application information."},
            {"name": "Mandatory document coverage", "status": document_status,
             "reason": f"Missing: {len(missing)} · awaiting review: {len(pending)} · replacement requested: {len(rejected)}."},
            {"name": "Configured income policy", "status": income_status, "reason": income_reason},
            {"name": "Accepted income evidence", "status": "Recorded" if income_evidence_accepted else "Needs review",
             "reason": "A current income-related proof has been accepted by staff." if income_evidence_accepted else "No current income-related proof has been accepted by staff."},
            {"name": "Verified credit information", "status": "Unavailable",
             "reason": "No verified credit-report integration or credit evidence is recorded."},
        ],
        "fired_rules": [{
            "id": rule.rule_id, "title": rule.title, "priority": rule.priority,
            "specificity": rule.specificity, "explanation": rule.explanation,
        } for rule in fired_rules],
        "bayesian_risk": bayesian_risk,
        "missing_information": missing_information,
        **({"credimate_report": build_credimate_report(application, requirements, latest_documents, missing_information)}
           if include_report else {}),
        "what_if": ({
            **({"monthly_income": monthly_income} if what_if_income is not None else {}),
            **(what_if_evidence or {}),
        } or None),
    }
