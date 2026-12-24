"""Fixed-order model metrics and a validation-only abstention policy."""

import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support


def classification_metrics(truth, scores, labels: tuple[str, ...]) -> dict:
    truth = np.asarray(truth, dtype=np.intp)
    predicted = scores.argmax(axis=1)
    indices = list(range(len(labels)))
    correct = int((truth == predicted).sum())
    result = {
        "labels": list(labels), "count": len(truth), "correct": correct,
        "incorrect": len(truth) - correct, "accuracy": correct / len(truth),
        "confusion_matrix": confusion_matrix(truth, predicted, labels=indices).tolist(),
    }
    fields = ("precision", "recall", "f1")
    for average in ("macro", "weighted"):
        values = precision_recall_fscore_support(
            truth, predicted, labels=indices, average=average, zero_division=0,
        )
        result[average] = dict(zip(fields, map(float, values[:3])))
    precision, recall, f1, support = precision_recall_fscore_support(
        truth, predicted, labels=indices, average=None, zero_division=0,
    )
    result["per_class"] = {
        label: {
            "precision": float(precision[i]), "recall": float(recall[i]),
            "f1": float(f1[i]), "support": int(support[i]),
        }
        for i, label in enumerate(labels)
    }
    return result


def accepted_predictions(scores, known, threshold: float) -> np.ndarray:
    return np.asarray(known, dtype=bool) & (scores.max(axis=1) >= threshold)


def confidence_metrics(truth, scores, known, threshold: float) -> dict:
    accepted = accepted_predictions(scores, known, threshold)
    count = int(accepted.sum())
    correct = (scores.argmax(axis=1) == truth) & accepted
    return {
        "threshold": threshold, "accepted": count, "abstained": len(scores) - count,
        "coverage": count / len(scores),
        "selective_accuracy": float(correct.sum() / count) if count else None,
    }


def select_threshold(truth, scores, known) -> dict:
    candidates = [
        confidence_metrics(truth, scores, known, threshold)
        for threshold in (0.40, 0.50, 0.60, 0.70, 0.80, 0.90)
    ]
    admissible = [
        row for row in candidates
        if row["accepted"] >= 10 and row["selective_accuracy"] >= 0.90
    ]
    selected = max(admissible, key=lambda row: (row["coverage"], row["threshold"])) \
        if admissible else candidates[2]
    return {
        "selected": selected, "candidates": candidates,
        "rule": "Maximize validation coverage with at least 10 accepted and 90% "
                "selective accuracy; prefer the higher threshold at equal coverage. "
                "Use 0.60 if no candidate qualifies. Abstain on all-OOV input.",
        "coverage_target_met": bool(admissible),
    }


def confidence_detail(truth, scores, known, threshold: float) -> dict:
    """Include error and abstention counts for comparing selective classifiers."""
    report = confidence_metrics(truth, scores, known, threshold)
    correct = int(((scores.argmax(axis=1) == truth)
                   & accepted_predictions(scores, known, threshold)).sum())
    return {
        **report, "correct_accepted": correct,
        "incorrect_accepted": report["accepted"] - correct,
        "abstention_rate": 1 - report["coverage"],
    }


def recovery_threshold(truth, scores, known) -> dict:
    candidates = [confidence_detail(truth, scores, known, threshold)
                  for threshold in (0.25, 0.35, 0.45, 0.55, 0.6, 0.7, 0.8, 0.9, 0.95)]
    eligible = [row for row in candidates if row["coverage"] >= 0.25]
    reliable = [row for row in eligible if row["selective_accuracy"] >= 0.90]
    if reliable:
        selected = max(reliable, key=lambda row: (row["coverage"], row["threshold"]))
    elif eligible:
        selected = max(eligible, key=lambda row: (row["selective_accuracy"], row["coverage"]))
    else:
        selected = candidates[-1]
    return {
        "selected": selected, "candidates": candidates,
        "rule": "Maximize validation coverage with accuracy >= 0.90 and coverage >= 0.25. "
                "Otherwise maximize selective accuracy at the coverage floor; use 0.95 "
                "if no threshold meets the floor. Abstain on all-OOV inputs.",
        "coverage_target_met": bool(reliable),
    }
