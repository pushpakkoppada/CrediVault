"""Transparent categorical Naive Bayes over explicitly synthetic training cases."""
import csv
import math
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Iterable


FEATURES = (
    "employment_type", "reported_income_vs_policy", "mandatory_documents",
    "income_evidence", "emi_burden_band", "credit_history", "bank_cashflow",
)
TARGET = "synthetic_risk_class"
TRAINING_DATA = Path(__file__).resolve().parent.parent / "data" / "synthetic_bayesian_training.csv"


class CategoricalNaiveBayes:
    """Multinomial categorical Naive Bayes with Laplace smoothing."""

    def __init__(self, alpha: float = 1.0):
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        self.alpha = alpha
        self.classes: tuple[str, ...] = ()
        self.class_counts: Counter[str] = Counter()
        self.feature_counts: dict[tuple[str, str, str], int] = defaultdict(int)
        self.domains: dict[str, set[str]] = defaultdict(set)
        self.total = 0

    def fit(self, rows: Iterable[dict[str, str]], features: tuple[str, ...] = FEATURES, target: str = TARGET):
        for row in rows:
            label = row.get(target, "").strip()
            if not label:
                continue
            self.class_counts[label] += 1
            self.total += 1
            for feature in features:
                value = row.get(feature, "").strip()
                if value:
                    self.feature_counts[(label, feature, value)] += 1
                    self.domains[feature].add(value)
        self.classes = tuple(sorted(self.class_counts))
        if not self.total or len(self.classes) < 2:
            raise ValueError("Training data must contain at least two target classes")
        return self

    def predict(self, evidence: dict[str, str | None], features: tuple[str, ...] = FEATURES) -> dict:
        observed = {
            feature: str(value)
            for feature, value in evidence.items()
            if feature in features and value is not None and str(value) != ""
        }
        log_scores = {}
        contributions = []
        class_likelihoods: dict[str, dict[str, float]] = {label: {} for label in self.classes}
        for label in self.classes:
            log_probability = math.log(self.class_counts[label] / self.total)
            for feature, value in observed.items():
                domain_size = max(1, len(self.domains[feature]))
                class_total = self.class_counts[label]
                count = self.feature_counts.get((label, feature, value), 0)
                likelihood = (count + self.alpha) / (class_total + self.alpha * domain_size)
                class_likelihoods[label][feature] = likelihood
                log_probability += math.log(likelihood)
            log_scores[label] = log_probability

        maximum = max(log_scores.values())
        unnormalized = {label: math.exp(score - maximum) for label, score in log_scores.items()}
        denominator = sum(unnormalized.values())
        probabilities = {label: score / denominator for label, score in unnormalized.items()}
        for feature, value in observed.items():
            contributions.append({
                "feature": feature,
                "observed_value": value,
                "likelihood_by_class": {
                    label: round(class_likelihoods[label][feature], 6) for label in self.classes
                },
            })
        risk_probability = probabilities.get("high", 0.0)
        missing = [feature for feature in features if feature not in observed]
        coverage = len(observed) / len(features) if features else 1.0
        uncertain = coverage < 0.70 or 0.35 <= risk_probability <= 0.65
        return {
            "risk_probability": round(risk_probability, 6),
            "lower_risk_probability": round(probabilities.get("lower", 0.0), 6),
            "prior_counts": dict(self.class_counts),
            "training_case_count": self.total,
            "synthetic_training_data": True,
            "smoothing_alpha": self.alpha,
            "evidence_used": contributions,
            "missing_evidence": missing,
            "evidence_coverage": round(coverage, 3),
            "uncertain": uncertain,
            "interpretation": (
                "Illustrative posterior from synthetic training cases; manual review is required."
                if uncertain else
                "Illustrative posterior from synthetic training cases; it is not an approval or rejection."
            ),
        }


@lru_cache(maxsize=1)
def load_synthetic_model() -> CategoricalNaiveBayes:
    with TRAINING_DATA.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return CategoricalNaiveBayes(alpha=1.0).fit(rows)


def assess_application_risk(
    employment_type: str,
    income_vs_policy: str,
    mandatory_documents: str,
    income_evidence: str,
    extra_evidence: dict[str, str] | None = None,
) -> dict:
    """Estimate a synthetic risk class from recorded evidence; omit unknown facts."""
    evidence: dict[str, str | None] = {
        "employment_type": employment_type,
        "reported_income_vs_policy": income_vs_policy,
        "mandatory_documents": mandatory_documents,
        "income_evidence": income_evidence,
        "emi_burden_band": None,
        "credit_history": None,
        "bank_cashflow": None,
    }
    if extra_evidence:
        for feature in ("emi_burden_band", "credit_history", "bank_cashflow"):
            if extra_evidence.get(feature) in {
                "emi_burden_band": {"low", "moderate", "high"},
                "credit_history": {"good", "thin", "adverse"},
                "bank_cashflow": {"positive", "variable", "negative"},
            }[feature]:
                evidence[feature] = extra_evidence[feature]
    return load_synthetic_model().predict(evidence)
