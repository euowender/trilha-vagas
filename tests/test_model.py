import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from trilha_vagas.catalog import generate_training_set
from trilha_vagas.features import extract_features
from trilha_vagas.model import LogisticRegression, auc, evaluate, train_test_split


def _xy(n=1200, seed=7):
    postings, y = generate_training_set(n=n, seed=seed)
    X = [extract_features(p)[0] for p in postings]
    return X, y


class TestLogisticRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.X, cls.y = _xy()
        cls.Xtr, cls.ytr, cls.Xte, cls.yte = train_test_split(cls.X, cls.y, seed=42)
        cls.model = LogisticRegression(len(cls.X[0])).fit(cls.Xtr, cls.ytr)

    def test_probabilities_in_range(self):
        for x in self.Xte[:20]:
            p = self.model.predict_proba(x)
            self.assertGreaterEqual(p, 0.0)
            self.assertLessEqual(p, 1.0)

    def test_loss_decreases(self):
        hist = self.model.loss_history
        self.assertLess(hist[-1], hist[0])

    def test_deterministic_training(self):
        again = LogisticRegression(len(self.X[0])).fit(self.Xtr, self.ytr)
        self.assertEqual(again.weights, self.model.weights)
        self.assertEqual(again.bias, self.model.bias)

    def test_learns_simulated_pattern(self):
        self.assertGreaterEqual(auc(self.model, self.Xte, self.yte), 0.72)

    def test_evaluate_counts_consistent(self):
        ev = evaluate(self.model, self.Xte, self.yte)
        self.assertEqual(ev["tp"] + ev["fp"] + ev["tn"] + ev["fn"], len(self.yte))
        self.assertEqual(ev["positives"], sum(self.yte))

    def test_auc_perfect_ranking(self):
        X = [[1.0], [0.9], [0.1], [0.0]]
        y = [1, 1, 0, 0]
        m = LogisticRegression(1)
        m.weights = [5.0]
        m.bias = -2.5
        self.assertEqual(auc(m, X, y), 1.0)

    def test_auc_no_positives(self):
        self.assertEqual(auc(self.model, [[0.0] * 8], [0]), 0.0)

    def test_split_is_stratified_and_deterministic(self):
        a = train_test_split(self.X, self.y, seed=42)
        b = train_test_split(self.X, self.y, seed=42)
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[3], b[3])
        self.assertGreater(sum(a[3]), 0)

    def test_serialization_roundtrip(self):
        restored = LogisticRegression.from_dict(self.model.to_dict())
        self.assertEqual(restored.weights, self.model.weights)
        self.assertAlmostEqual(restored.bias, self.model.bias)

    def test_negative_signal_weight(self):
        from trilha_vagas.features import FEATURE_NAMES
        idx = FEATURE_NAMES.index("negative_signals")
        self.assertLess(self.model.weights[idx], 0)


class TestTrainingSet(unittest.TestCase):
    def test_generates_requested_count(self):
        postings, y = generate_training_set(n=50)
        self.assertEqual(len(postings), 50)
        self.assertEqual(len(y), 50)

    def test_deterministic_with_seed(self):
        _, y1 = generate_training_set(n=80, seed=3)
        _, y2 = generate_training_set(n=80, seed=3)
        self.assertEqual(y1, y2)

    def test_both_classes_present(self):
        _, y = generate_training_set(n=200)
        self.assertGreater(sum(y), 0)
        self.assertLess(sum(y), len(y))

    def test_postings_marked_simulated(self):
        postings, _ = generate_training_set(n=20)
        self.assertTrue(all(p["simulada"] for p in postings))


if __name__ == "__main__":
    unittest.main()
