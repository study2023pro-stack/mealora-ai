"""Run the bounded Phase 05B diagnostic, training or frozen comparison."""

import argparse
from dataclasses import replace
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from scripts.data.intent_v031 import DATA_V031, RECEIPT
from src.ai.artifacts import (
    DATA, FIGURES, METRICS, PREDICTIONS, ROOT, checked_split, file_hash,
    model_paths, read_json, write_json,
)
from src.ai.evaluation import _challenge_report, _test_report, _write_predictions
from src.ai.inference import load_model, scores_for_texts
from src.ai.metrics import classification_metrics, confidence_detail, recovery_threshold
from src.ai.training import train_and_freeze
from src.ai.vectorization import LabelCodec, text_tensor

VERSION = "0.3.1"
BASELINE = "0.3.0"


def configurations(base):
    compact = replace(
        base, max_tokens=3000, embedding_dim=48, batch_size=24, dropout=0.35,
        learning_rate=0.0025, max_epochs=45, patience=6,
    )
    return [
        ("regularized_48d", "Compact embedding and stronger dropout for overfitting.",
         compact),
        ("lower_dropout_48d", "Check whether the larger corpus can support less dropout.",
         replace(compact, dropout=0.20)),
        ("recurrent_48", "Test more recurrent capacity with moderate regularization.",
         replace(compact, lstm_units=48, dense_units=48, dropout=0.30, learning_rate=0.0015)),
    ]


def logistic_report(train, validation, codec):
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
        LogisticRegression(alpha=0.25, max_iter=1000, random_state=42),
    )
    model.fit([row["text_normalized"] for row in train],
              codec.encode(row["intent"] for row in train))
    scores = model.predict_proba([row["text_normalized"] for row in validation])
    truth = codec.encode(row["intent"] for row in validation)
    return classification_metrics(truth, scores, codec.labels)


def validation_data(data_dir):
    manifest = read_json(ROOT / data_dir / "split_manifest.json")
    return [checked_split(ROOT, name, manifest, data_dir=data_dir)[0]
            for name in ("train", "validation")]


def diagnose():
    from collections import Counter

    train, validation = validation_data(DATA)
    classifier = load_model()
    vectorizer = classifier.model.get_layer("vectorization")

    def tokens(rows):
        texts = [row["text_normalized"] for row in rows]
        ids = vectorizer(text_tensor(texts)).numpy()
        total = int((ids != 0).sum())
        oov = int((ids == 1).sum())
        return {"tokens": total, "oov_tokens": oov, "oov_rate": oov / total,
                "max_length": max(len(text.split()) for text in texts)}

    history = read_json(ROOT / METRICS / "experiment_results.json")
    selected = next(run for run in history["experiments"] if run["name"] == history["selected"])
    return {
        "train_tokens": tokens(train), "validation_tokens": tokens(validation),
        "validation_counts": dict(Counter(row["intent"] for row in validation)),
        "vocabulary": vectorizer.vocabulary_size(), "bilstm_train": selected["training"],
        "bilstm_validation": selected["validation"],
        "logistic_regression": logistic_report(train, validation, classifier.codec),
        "all_original_experiments": [
            {key: run[key] for key in ("name", "epochs", "best_epoch", "config")}
            for run in history["experiments"]
        ],
    }


def train(output):
    codec = LabelCodec(read_json(ROOT / DATA / "label_mapping.json"))
    train_rows, validation = validation_data(DATA_V031)
    comparison = logistic_report(train_rows, validation, codec)
    metadata = train_and_freeze(
        ROOT, output, data_dir=DATA_V031, version=VERSION, configurations=configurations,
        threshold_policy=recovery_threshold,
    )
    classifier = load_model(output, version=VERSION)
    texts = [row["text_normalized"] for row in validation]
    truth = codec.encode(row["intent"] for row in validation)
    scores, known = scores_for_texts(classifier.model, texts)
    ids = classifier.model.get_layer("vectorization")(text_tensor(texts)).numpy()
    write_json(output / METRICS / "validation_diagnostics.json", {
        "tfidf_logistic_regression": comparison,
        "candidate_oov_tokens": int((ids == 1).sum()),
        "candidate_tokens": int((ids != 0).sum()),
        "confidence_by_intent": {
            name: confidence_detail(truth[truth == i], scores[truth == i],
                                    known[truth == i], classifier.threshold)
            for i, name in enumerate(codec.labels)
        },
    })
    print(f"Frozen {metadata['selected_experiment']} with threshold {classifier.threshold:.2f}")


def evaluate(output):
    folder = output / METRICS
    manifest = read_json(ROOT / DATA_V031 / "split_manifest.json")
    receipt = read_json(ROOT / RECEIPT)
    _, candidate_path = model_paths(VERSION)
    metadata = read_json(output / candidate_path)
    candidate = load_model(output, version=VERSION)
    baseline = load_model()
    # Both models and the validation-only policy must exist before held-out data is read.
    with (folder / "heldout_started.json").open("x", encoding="utf-8") as flag:
        flag.write('{"purpose": "first fixed-model held-out evaluation"}\n')
    rows = {}
    for name in ("test", "challenge"):
        rows[name], digest = checked_split(ROOT, name, manifest, data_dir=DATA_V031)
        if digest != receipt[name] or digest != metadata["dataset_sha256"][name]:
            raise ValueError(f"Frozen {name} checksum mismatch")
    for classifier, root in ((baseline, ROOT), (candidate, output)):
        artifact, info = model_paths(classifier.version)
        provenance = {
            "model_version": classifier.version,
            "artifact_sha256": file_hash(root / artifact),
            "metadata_sha256": file_hash(root / info),
        }
        suffix = "" if classifier.version == VERSION else "_baseline"
        test, test_records = _test_report(
            classifier, rows["test"], {**provenance, "dataset_sha256": receipt["test"]},
        )
        truth = classifier.codec.encode(row["intent"] for row in rows["test"])
        scores, known = scores_for_texts(
            classifier.model, [row["text_normalized"] for row in rows["test"]],
        )
        test["confidence_policy"] = confidence_detail(truth, scores, known, classifier.threshold)
        test["confidence_by_intent"] = {
            name: confidence_detail(truth[truth == i], scores[truth == i],
                                    known[truth == i], classifier.threshold)
            for i, name in enumerate(classifier.codec.labels)
        }
        challenge, challenge_records = _challenge_report(
            classifier, rows["challenge"],
            {**provenance, "dataset_sha256": receipt["challenge"]},
        )
        _write_predictions(output / PREDICTIONS / f"test_predictions{suffix}.csv", test_records)
        _write_predictions(output / PREDICTIONS / f"challenge_predictions{suffix}.csv", challenge_records)
        write_json(folder / f"test_metrics{suffix}.json", test)
        write_json(folder / f"challenge_metrics{suffix}.json", challenge)
        print(f"{classifier.version}: test accuracy={test['accuracy']:.4f}, "
              f"macro F1={test['macro']['f1']:.4f}")


def figures(output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.metrics import ConfusionMatrixDisplay
    import numpy as np

    report = read_json(output / METRICS / "test_metrics.json")
    _, info = model_paths(VERSION)
    policy = read_json(output / info)["confidence"]
    folder = output / FIGURES
    folder.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 9))
    ConfusionMatrixDisplay(
        np.array(report["confusion_matrix"]), display_labels=report["labels"],
    ).plot(ax=ax, xticks_rotation=45, cmap="Blues", colorbar=False)
    ax.set_title(f"Phase 05B frozen test (n={report['count']})")
    fig.savefig(folder / "confusion_matrix.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    candidates = [row for row in policy["candidates"] if row["accepted"]]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot([r["coverage"] for r in candidates], [r["selective_accuracy"] for r in candidates], "o-")
    selected = policy["selected"]
    if selected["accepted"]:
        ax.scatter(selected["coverage"], selected["selective_accuracy"], label="Selected threshold")
        ax.legend()
    ax.set(xlabel="Coverage", ylabel="Accuracy among accepted",
           title="Validation confidence versus coverage", xlim=(0, 1), ylim=(0, 1.02))
    fig.savefig(folder / "confidence_coverage.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["diagnose", "train", "evaluate", "figures"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.stage == "diagnose":
        write_json(args.output / METRICS / "diagnostics.json", diagnose())
    else:
        {"train": train, "evaluate": evaluate, "figures": figures}[args.stage](args.output)
