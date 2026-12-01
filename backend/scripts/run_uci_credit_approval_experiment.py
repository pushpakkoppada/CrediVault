"""Reproducible categorical Naive Bayes benchmark for UCI crx.data.

The anonymized A1-A15 columns are kept as anonymous categorical tokens. Missing
values ('?') are marginalized by omitting that feature from the likelihood.
"""
import argparse
from bisect import bisect_right
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path


SEED = 2762026
FEATURES = tuple(f"A{i}" for i in range(1, 16))
TARGET = "class"


def load_rows(path: Path) -> list[dict[str, str]]:
    rows = []
    with path.open(newline="", encoding="utf-8") as stream:
        for line_number, values in enumerate(csv.reader(stream), start=1):
            if not values or all(not value.strip() for value in values):
                continue
            values = [value.strip() for value in values]
            if len(values) != 16 or values[-1] not in {"+", "-"}:
                raise ValueError(f"Expected 15 anonymous attributes and +/- target at line {line_number}")
            rows.append({**{feature: value for feature, value in zip(FEATURES, values[:15])}, TARGET: values[-1]})
    return rows


def stratified_split(rows: list[dict[str, str]], test_fraction: float = 0.2, seed: int = SEED):
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row[TARGET]].append(row)
    rng = random.Random(seed)
    train, test = [], []
    for label in sorted(grouped):
        group = grouped[label][:]
        rng.shuffle(group)
        test_count = max(1, round(len(group) * test_fraction))
        test.extend(group[:test_count])
        train.extend(group[test_count:])
    rng.shuffle(train)
    rng.shuffle(test)
    return train, test


class CategoricalNaiveBayes:
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.class_counts: Counter[str] = Counter()
        self.feature_counts: dict[tuple[str, str, str], int] = defaultdict(int)
        self.domains: dict[str, set[str]] = defaultdict(set)
        self.numeric_boundaries: dict[str, list[float]] = {}

    @staticmethod
    def _number(value: str):
        try:
            return float(value) if value and value != "?" else None
        except ValueError:
            return None

    def _encode(self, feature: str, value: str) -> str:
        if value == "?" or not value:
            return ""
        if feature in self.numeric_boundaries:
            number = self._number(value)
            return "" if number is None else f"bin-{bisect_right(self.numeric_boundaries[feature], number)}"
        return value

    def fit(self, rows: list[dict[str, str]]):
        for row in rows:
            label = row[TARGET]
            self.class_counts[label] += 1
            for feature in FEATURES:
                if row[feature] and row[feature] != "?":
                    self.domains[feature].add(row[feature])
        # Infer numeric-valued columns from training rows alone. Quartile cut
        # points are also learned from training only to avoid test leakage.
        for feature in FEATURES:
            values = [self._number(row[feature]) for row in rows if row[feature] != "?"]
            numbers = sorted(value for value in values if value is not None)
            if numbers and len(numbers) / max(1, len(values)) >= 0.8:
                cuts = sorted({numbers[min(len(numbers) - 1, int(len(numbers) * q / 4))] for q in (1, 2, 3)})
                self.numeric_boundaries[feature] = cuts
        for row in rows:
            label = row[TARGET]
            for feature in FEATURES:
                value = self._encode(feature, row[feature])
                if value:
                    self.feature_counts[(label, feature, value)] += 1
                    self.domains[feature].add(value)
        return self

    def predict(self, row: dict[str, str]) -> str:
        total = sum(self.class_counts.values())
        scores = {}
        for label, class_count in self.class_counts.items():
            score = math.log(class_count / total)
            for feature in FEATURES:
                value = self._encode(feature, row[feature])
                if not value:
                    continue
                domain_size = max(1, len(self.domains[feature]))
                count = self.feature_counts[(label, feature, value)]
                probability = (count + self.alpha) / (class_count + self.alpha * domain_size)
                score += math.log(probability)
            scores[label] = score
        return max(scores, key=scores.get)


def evaluate(actual: list[str], predicted: list[str]) -> dict:
    labels = ("+", "-")
    matrix = {truth: {guess: 0 for guess in labels} for truth in labels}
    for truth, guess in zip(actual, predicted):
        matrix[truth][guess] += 1
    tp = matrix["+"]["+"]
    fp = matrix["-"]["+"]
    fn = matrix["+"]["-"]
    total = len(actual)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    return {
        "accuracy": round((matrix["+"]["+"] + matrix["-"]["-"]) / total, 6) if total else 0.0,
        "precision_positive_class_plus": round(precision, 6),
        "recall_positive_class_plus": round(recall, 6),
        "f1_positive_class_plus": round(f1, 6),
        "confusion_matrix_rows_actual_columns_predicted": matrix,
    }


def run(data_path: Path) -> dict:
    rows = load_rows(data_path)
    train, test = stratified_split(rows)
    model = CategoricalNaiveBayes(alpha=1.0).fit(train)
    predictions = [model.predict(row) for row in test]
    result = {
        "dataset": "UCI Credit Approval (crx.data)",
        "source": "https://archive.ics.uci.edu/dataset/27/credit+approval",
        "instances": len(rows), "features": list(FEATURES),
        "feature_names_are_anonymized": True,
        "missing_value_token": "? (ignored for the affected feature likelihood)",
        "model": "Categorical Naive Bayes, Laplace alpha=1.0",
        "preprocessing": "Missing '?' values are omitted per feature; numeric-valued columns are inferred on training data and quartile-binned using training-only cut points; categorical values are kept as tokens.",
        "split": {"method": "stratified holdout", "train_fraction": 0.8, "test_fraction": 0.2, "seed": SEED,
                  "train_instances": len(train), "test_instances": len(test)},
        "training_class_counts": dict(Counter(row[TARGET] for row in train)),
        "test_class_counts": dict(Counter(row[TARGET] for row in test)),
        "metrics": evaluate([row[TARGET] for row in test], predictions),
        "limitations": "Single deterministic holdout on a small historical dataset; results are educational and not evidence for current lending policy or real applicants.",
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", nargs="?", type=Path, default=Path(__file__).resolve().parents[1] / "data" / "crx.data")
    parser.add_argument("--output", type=Path, help="Optional JSON path for the measured results")
    args = parser.parse_args()
    result = run(args.data)
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
