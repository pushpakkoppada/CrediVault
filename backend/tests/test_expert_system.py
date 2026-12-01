import unittest
from types import SimpleNamespace

from app.assessment import RULES, assess_evidence
from app.expert_system import Rule, forward_chain


class ForwardChainingTests(unittest.TestCase):
    def test_infers_new_facts_then_selects_specific_recommendation(self):
        rules = (
            Rule("D1", "derive status", (("source", True),), "status", "ready", 10, "derived"),
            Rule("R1", "specific result", (("status", "ready"),), "recommendation", "specific", 10, "specific", "recommendation"),
            Rule("R2", "fallback", (("exists", True),), "recommendation", "fallback", 1, "fallback", "recommendation"),
        )
        result = forward_chain({"source": True, "exists": True}, rules)
        self.assertEqual(result["facts"]["status"], "ready")
        self.assertEqual(result["facts"]["recommendation"], "specific")
        self.assertEqual([rule.rule_id for rule in result["fired_rules"]], ["D1", "R1"])

    def test_priority_then_specificity_resolves_conflicting_conclusions(self):
        rules = (
            Rule("LOW", "low", (("a", True),), "state", "low", 1, "low"),
            Rule("HIGH", "high", (("a", True), ("b", True)), "state", "high", 2, "high"),
        )
        result = forward_chain({"a": True, "b": True}, rules)
        self.assertEqual(result["facts"]["state"], "high")
        self.assertEqual([rule.rule_id for rule in result["fired_rules"]], ["HIGH"])

    def test_specificity_breaks_equal_priority_ties(self):
        rules = (
            Rule("BROAD", "broad", (("a", True),), "state", "broad", 5, "broad"),
            Rule("SPECIFIC", "specific", (("a", True), ("b", True)), "state", "specific", 5, "specific"),
        )
        result = forward_chain({"a": True, "b": True}, rules)
        self.assertEqual(result["facts"]["state"], "specific")
        self.assertEqual([rule.rule_id for rule in result["fired_rules"]], ["SPECIFIC"])


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.application = SimpleNamespace(
            loan_category="education", purpose="Tuition", requested_amount=250000,
            tenure_months=36, monthly_income=45000, employment_type="salaried",
            status="in_review", document_context={"purpose_type": "domestic"},
        )
        self.policy = SimpleNamespace(minimum_monthly_income=30000, loan_category="education", version=1)
        self.requirements = [
            {"id": "admission", "label": "Admission letter", "classification": "mandatory"},
            {"id": "income", "label": "Income proof", "classification": "mandatory"},
            {"id": "passport", "label": "Passport", "classification": "not_applicable"},
        ]

    def test_missing_mandatory_proof_requests_additional_documents(self):
        result = assess_evidence(self.application, self.requirements, [], self.policy)
        self.assertEqual(result["result"], "Additional documents required")
        self.assertIsNone(result["bayesian_risk"])
        self.assertIn("DOC-MISSING", [item["id"] for item in result["fired_rules"]])
        self.assertNotIn("Passport", result["missing_information"][0]["items"])

    def test_rejected_mandatory_proof_has_priority_over_other_missing_proof(self):
        rejected = SimpleNamespace(document_type="admission", review_status="rejected", version_number=1, id="a")
        result = assess_evidence(self.application, self.requirements, [rejected], self.policy)
        self.assertEqual(result["result"], "Replacement document required")
        self.assertIn("DOC-REJECTED", [item["id"] for item in result["fired_rules"]])

    def test_what_if_changes_only_scenario_income(self):
        documents = [
            SimpleNamespace(document_type="admission", review_status="accepted", version_number=1, id="a"),
            SimpleNamespace(document_type="income", review_status="accepted", version_number=1, id="i"),
        ]
        result = assess_evidence(self.application, self.requirements, documents, self.policy, what_if_income=10000)
        self.assertEqual(self.application.monthly_income, 45000)
        self.assertEqual(result["what_if"]["monthly_income"], 10000)
        self.assertEqual(result["result"], "Manual review: reported income is below configured threshold")

    def test_complete_evidence_is_referred_to_officer_not_approved(self):
        documents = [
            SimpleNamespace(document_type="admission", review_status="accepted", version_number=1, id="a"),
            SimpleNamespace(document_type="income", review_status="accepted", version_number=1, id="i"),
        ]
        result = assess_evidence(self.application, self.requirements, documents, self.policy)
        self.assertEqual(result["result"], "Ready for officer review")
        self.assertNotIn("approve", result["result"].lower())
        self.assertIsNotNone(result["bayesian_risk"])

    def test_credimate_report_uses_recorded_facts_and_latest_document_versions(self):
        old = SimpleNamespace(document_type="admission", review_status="rejected", version_number=1, id="old")
        current = SimpleNamespace(document_type="admission", review_status="accepted", version_number=2, id="new")
        result = assess_evidence(self.application, self.requirements, [old, current], self.policy, include_report=True)
        report = result["credimate_report"]
        self.assertEqual(report["application"]["reported_monthly_income"], 45000)
        self.assertEqual(report["application"]["document_context"], {"purpose_type": "domestic"})
        self.assertEqual(report["documents"], [
            {"label": "Admission letter", "review_status": "accepted", "version": 2},
        ])
        self.assertEqual(report["next_actions"][0]["evidence"], ["Income proof"])


if __name__ == "__main__":
    unittest.main()
