"""Logistic regression from scratch (batch gradient descent, L2-regularized).

Deterministic: zero initialization and a fixed learning-rate schedule make
training fully reproducible for a given dataset.
"""

from __future__ import annotations

import math


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


class LogisticRegression:
    def __init__(self, n_features: int, lr: float = 0.5, epochs: int = 1200,
                 l2: float = 0.01):
        self.weights = [0.0] * n_features
        self.bias = 0.0
        self.lr = lr
        self.epochs = epochs
        self.l2 = l2
        self.loss_history = []

    def predict_proba(self, x) -> float:
        z = self.bias + sum(w * xi for w, xi in zip(self.weights, x))
        return _sigmoid(z)

    def predict(self, x, threshold: float = 0.5) -> int:
        return 1 if self.predict_proba(x) >= threshold else 0

    def _loss(self, X, y) -> float:
        eps = 1e-12
        total = 0.0
        for xi, yi in zip(X, y):
            p = min(1 - eps, max(eps, self.predict_proba(xi)))
            total += -(yi * math.log(p) + (1 - yi) * math.log(1 - p))
        reg = self.l2 * sum(w * w for w in self.weights)
        return total / len(X) + reg

    def fit(self, X, y):
        n = len(X)
        d = len(self.weights)
        for epoch in range(self.epochs):
            grad_w = [0.0] * d
            grad_b = 0.0
            for xi, yi in zip(X, y):
                err = self.predict_proba(xi) - yi
                for j in range(d):
                    grad_w[j] += err * xi[j]
                grad_b += err
            lr = self.lr / (1.0 + 0.01 * epoch)
            for j in range(d):
                grad = grad_w[j] / n + 2 * self.l2 * self.weights[j]
                self.weights[j] -= lr * grad
            self.bias -= lr * (grad_b / n)
            if epoch % 50 == 0 or epoch == self.epochs - 1:
                self.loss_history.append(self._loss(X, y))
        return self

    def to_dict(self):
        return {"weights": self.weights, "bias": self.bias}

    @classmethod
    def from_dict(cls, data):
        model = cls(len(data["weights"]))
        model.weights = list(data["weights"])
        model.bias = float(data["bias"])
        return model


def auc(model, X, y):
    """Rank-based AUC: probability a random positive scores above a random
    negative. The right metric for a prioritization score."""
    pos = [model.predict_proba(x) for x, v in zip(X, y) if v == 1]
    neg = [model.predict_proba(x) for x, v in zip(X, y) if v == 0]
    if not pos or not neg:
        return 0.0
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1
            elif p == n:
                wins += 0.5
    return round(wins / (len(pos) * len(neg)), 4)


def evaluate(model, X, y, threshold: float = 0.5):
    """Return confusion counts and precision/recall/F1/accuracy."""
    tp = fp = tn = fn = 0
    for xi, yi in zip(X, y):
        pred = model.predict(xi, threshold)
        if pred == 1 and yi == 1:
            tp += 1
        elif pred == 1 and yi == 0:
            fp += 1
        elif pred == 0 and yi == 0:
            tn += 1
        else:
            fn += 1
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    accuracy = (tp + tn) / len(y) if y else 0.0
    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision, 4), "recall": round(recall, 4),
        "f1": round(f1, 4), "accuracy": round(accuracy, 4),
        "auc": auc(model, X, y),
        "n": len(y), "positives": sum(y),
    }


def train_test_split(X, y, test_ratio=0.25, seed=42):
    """Deterministic stratified split."""
    import random
    rng = random.Random(seed)
    pos = [i for i, v in enumerate(y) if v == 1]
    neg = [i for i, v in enumerate(y) if v == 0]
    rng.shuffle(pos)
    rng.shuffle(neg)
    n_pos_test = max(1, int(len(pos) * test_ratio)) if pos else 0
    n_neg_test = max(1, int(len(neg) * test_ratio)) if neg else 0
    test_idx = set(pos[:n_pos_test] + neg[:n_neg_test])
    X_train = [x for i, x in enumerate(X) if i not in test_idx]
    y_train = [v for i, v in enumerate(y) if i not in test_idx]
    X_test = [x for i, x in enumerate(X) if i in test_idx]
    y_test = [v for i, v in enumerate(y) if i in test_idx]
    return X_train, y_train, X_test, y_test
