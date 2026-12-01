import unittest

from scripts.run_uci_credit_approval_experiment import CategoricalNaiveBayes, evaluate, stratified_split


class UciExperimentTests(unittest.TestCase):
    def test_stratified_split_is_reproducible_and_keeps_both_classes(self):
        rows = [{"class": label, **{f"A{i}": str(i) for i in range(1, 16)}}
                for label in ("+", "-") for _ in range(10)]
        train, test = stratified_split(rows)
        self.assertEqual(len(test), 4)
        self.assertEqual({row["class"] for row in test}, {"+", "-"})
        self.assertEqual(test, stratified_split(rows)[1])

    def test_numeric_binning_and_missing_value_prediction(self):
        rows = []
        for label, prefix, start in (("+", "a", 1), ("-", "b", 20)):
            for offset in range(10):
                row = {f"A{i}": f"{start + offset}.0" for i in range(1, 16)}
                row["A1"] = prefix
                row["A2"] = "?" if offset == 0 else row["A2"]
                row["class"] = label
                rows.append(row)
        model = CategoricalNaiveBayes().fit(rows)
        self.assertIn("A2", model.numeric_boundaries)
        self.assertEqual(model.predict({**rows[0], "A2": "?"}), "+")

    def test_metrics_return_confusion_and_binary_scores(self):
        result = evaluate(["+", "+", "-", "-"], ["+", "-", "+", "-"])
        self.assertEqual(result["accuracy"], 0.5)
        self.assertEqual(result["precision_positive_class_plus"], 0.5)
        self.assertEqual(result["recall_positive_class_plus"], 0.5)
        self.assertEqual(result["f1_positive_class_plus"], 0.5)
        self.assertEqual(result["confusion_matrix_rows_actual_columns_predicted"]["+"]["-"], 1)


if __name__ == "__main__":
    unittest.main()
