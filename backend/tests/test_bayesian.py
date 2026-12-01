import unittest

from app.bayesian import CategoricalNaiveBayes, assess_application_risk


class BayesianTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"x": "safe", "synthetic_risk_class": "lower"},
            {"x": "safe", "synthetic_risk_class": "lower"},
            {"x": "risky", "synthetic_risk_class": "high"},
            {"x": "risky", "synthetic_risk_class": "high"},
        ]
        self.model = CategoricalNaiveBayes().fit(self.rows, features=("x",))

    def test_priors_and_observed_feature_change_posterior(self):
        self.assertEqual(self.model.class_counts, {"lower": 2, "high": 2})
        safe = self.model.predict({"x": "safe"}, features=("x",))
        risky = self.model.predict({"x": "risky"}, features=("x",))
        self.assertLess(safe["risk_probability"], 0.5)
        self.assertGreater(risky["risk_probability"], 0.5)

    def test_unknown_value_uses_laplace_smoothing(self):
        result = self.model.predict({"x": "unseen"}, features=("x",))
        self.assertEqual(result["evidence_used"][0]["likelihood_by_class"], {"high": 0.25, "lower": 0.25})

    def test_missing_facts_are_reported_and_marked_uncertain(self):
        result = assess_application_risk("salaried", "meets", "missing", "not_accepted")
        self.assertTrue(result["uncertain"])
        self.assertEqual(result["missing_evidence"], ["emi_burden_band", "credit_history", "bank_cashflow"])
        self.assertTrue(result["synthetic_training_data"])

    def test_what_if_evidence_changes_probability(self):
        base = assess_application_risk("salaried", "meets", "complete", "accepted")
        adverse = assess_application_risk("salaried", "meets", "complete", "accepted", {
            "emi_burden_band": "high", "credit_history": "adverse", "bank_cashflow": "negative",
        })
        self.assertNotEqual(base["risk_probability"], adverse["risk_probability"])
        self.assertEqual(len(adverse["missing_evidence"]), 0)


if __name__ == "__main__":
    unittest.main()
