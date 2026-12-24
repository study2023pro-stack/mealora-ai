"""Verify the validation-only coverage and accuracy decision."""

import numpy as np

from src.ai.metrics import recovery_threshold


def test_recovery_threshold_filters_oov_and_keeps_coverage():
    scores = np.array([[0.97, 0.03], [0.84, 0.16], [0.51, 0.49], [0.99, 0.01]])
    truth = np.array([0, 0, 1, 0])
    known = np.array([True, True, True, False])
    policy = recovery_threshold(truth, scores, known)
    assert policy["coverage_target_met"]
    assert policy["selected"]["threshold"] == 0.8
    assert policy["selected"]["coverage"] == 0.5
    assert policy["selected"]["incorrect_accepted"] == 0


def test_recovery_threshold_reports_failed_reliability_target():
    scores = np.array([[0.95, 0.05], [0.85, 0.15], [0.2, 0.8], [0.1, 0.9]])
    truth = np.array([1, 0, 0, 1])
    known = np.ones(4, dtype=bool)
    policy = recovery_threshold(truth, scores, known)
    assert not policy["coverage_target_met"]
    assert policy["selected"]["coverage"] >= 0.25
    assert policy["selected"]["selective_accuracy"] < 0.9
