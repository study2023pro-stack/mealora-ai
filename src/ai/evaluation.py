"""Score the frozen test and separate challenge using a finalized bundle."""

import csv
from collections import Counter
from pathlib import Path

import keras
import numpy as np

from src.ai.artifacts import (
    DATA, FROZEN_RECEIPT, METADATA, METRICS, PREDICTIONS, checked_split,
    file_hash, read_json, write_json,
)
from src.ai.inference import load_model, scores_for_texts
from src.ai.metrics import accepted_predictions, classification_metrics, confidence_metrics


def _write_predictions(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _test_report(classifier, rows, provenance):
    texts = [row["text_normalized"] for row in rows]
    truth = classifier.codec.encode(row["intent"] for row in rows)
    scores, known = scores_for_texts(classifier.model, texts)
    accepted = accepted_predictions(scores, known, classifier.threshold)
    report = {
        **provenance,
        **classification_metrics(truth, scores, classifier.codec.labels),
        "loss": float(keras.losses.sparse_categorical_crossentropy(truth, scores).numpy().mean()),
        "confidence_policy": confidence_metrics(truth, scores, known, classifier.threshold),
    }
    records = [
        {
            "sample_id": row["sample_id"], "expected": row["intent"],
            "predicted": classifier.codec.decode(int(score.argmax())),
            "probability": float(score.max()), "abstained": not use,
            **{f"score_{label}": float(score[i]) for i, label in enumerate(classifier.codec.labels)},
        }
        for row, score, use in zip(rows, scores, accepted, strict=True)
    ]
    return report, records


def _challenge_report(classifier, rows, provenance):
    results = classifier.predict_batch([row["text"] for row in rows])
    groups = {
        action: Counter(total=0, abstained=0, confident=0)
        for action in ("classify", "clarify", "unsupported", "out_of_domain")
    }
    counts = Counter(correct=0, incorrect=0, raw_correct=0)
    records = []
    for row, result in zip(rows, results, strict=True):
        action = row["expected_action"]
        group = groups[action]
        group["total"] += 1
        group["abstained" if result.low_confidence else "confident"] += 1
        if action == "classify":
            correct = row["intent"] == result.intent
            counts["raw_correct"] += int(correct)
            if not result.low_confidence:
                counts["correct" if correct else "incorrect"] += 1
        records.append({
            "sample_id": row["sample_id"], "expected_action": action,
            "expected_intent": row["intent"], "predicted_intent": result.intent,
            "probability": result.probability, "abstained": result.low_confidence,
            "reason": result.reason,
        })
    classify = groups.pop("classify")
    total = classify["total"]
    confident = classify["confident"]
    return {
        **provenance, "count": len(rows), "threshold": classifier.threshold,
        "classification": {
            **dict(classify), "correct": counts["correct"], "incorrect": counts["incorrect"],
            "accuracy": counts["correct"] / total, "coverage": confident / total,
            "selective_accuracy": counts["correct"] / confident if confident else None,
            "raw_accuracy": counts["raw_correct"] / total,
        },
        "routing": {
            action: {"total": row["total"], "abstained": row["abstained"],
                     "incorrectly_confident": row["confident"]}
            for action, row in groups.items()
        },
    }, records


def evaluate_frozen(root: Path, bundle: Path) -> tuple[dict, dict]:
    metrics = bundle / METRICS
    lock = metrics / ".evaluation-running"
    with lock.open("x", encoding="utf-8"):
        pass
    try:
        if (metrics / "test_metrics.json").exists():
            raise FileExistsError("Final evaluation already recorded for this bundle")
        metadata = read_json(bundle / METADATA)
        classifier = load_model(bundle)
        frozen_metadata = file_hash(bundle / METADATA)
        manifest = read_json(root / DATA / "split_manifest.json")
        test_rows, test_hash = checked_split(root, "test", manifest)
        receipt = (root / FROZEN_RECEIPT).read_text(encoding="utf-8").split()[0]
        if not receipt == test_hash == metadata["dataset_sha256"]["test"]:
            raise ValueError("Frozen test checksum does not match the finalized model")
        challenge_rows, challenge_hash = checked_split(root, "challenge", manifest)
        if challenge_hash != metadata["dataset_sha256"]["challenge"]:
            raise ValueError("Challenge checksum does not match the finalized model")
        provenance = {
            "model_version": classifier.version, "metadata_sha256": frozen_metadata,
            "artifact_sha256": metadata["artifact"]["sha256"],
        }
        test, test_records = _test_report(
            classifier, test_rows, {**provenance, "dataset_sha256": test_hash},
        )
        challenge, challenge_records = _challenge_report(
            classifier, challenge_rows, {**provenance, "dataset_sha256": challenge_hash},
        )
        _write_predictions(bundle / PREDICTIONS / "test_predictions.csv", test_records)
        _write_predictions(bundle / PREDICTIONS / "challenge_predictions.csv", challenge_records)
        write_json(metrics / "challenge_metrics.json", challenge)
        write_json(metrics / "test_metrics.json", test)
        return test, challenge
    finally:
        lock.unlink()
