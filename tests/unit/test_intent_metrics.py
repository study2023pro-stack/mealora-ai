"""Deterministic checks for classification and abstention metrics."""

import numpy as np
import pytest

from src.ai.metrics import classification_metrics, confidence_metrics, select_threshold


def test_metrics_keep_missing_class_in_fixed_order():
    scores = np.array([[0.8, 0.1, 0.1], [0.6, 0.3, 0.1], [0.1, 0.8, 0.1]])
    metrics = classification_metrics([0, 1, 1], scores, ("a", "b", "c"))
    assert metrics["accuracy"] == pytest.approx(2 / 3)
    assert metrics["macro"]["f1"] == pytest.approx(4 / 9)
    assert metrics["weighted"]["f1"] == pytest.approx(2 / 3)
    assert metrics["correct"] == 2
    assert metrics["incorrect"] == 1
    assert metrics["confusion_matrix"] == [[1, 0, 0], [1, 1, 0], [0, 0, 0]]
    assert metrics["per_class"]["c"]["support"] == 0


def test_threshold_is_inclusive_and_respects_oov_gate():
    truth = np.array([0, 1, 0])
    scores = np.array([[0.60, 0.40], [0.10, 0.90], [0.49, 0.51]])
    known = np.array([True, False, True])
    metrics = confidence_metrics(truth, scores, known, 0.60)
    assert metrics == {
        "threshold": 0.60, "accepted": 1, "abstained": 2,
        "coverage": 1 / 3, "selective_accuracy": 1.0,
    }
    policy = select_threshold(truth, scores, known)
    assert policy["selected"]["threshold"] == 0.60
    assert confidence_metrics(truth, scores, known, 0.90)["selective_accuracy"] is None
