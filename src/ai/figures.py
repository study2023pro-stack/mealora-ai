"""Generate compact academic figures directly from recorded model results."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.ai.artifacts import FIGURES, METRICS, read_json


def render_figures(bundle: Path) -> None:
    metrics = bundle / METRICS
    target = bundle / FIGURES
    target.mkdir(parents=True, exist_ok=True)
    runs = read_json(metrics / "experiment_results.json")
    history = read_json(metrics / "training_history.json")[runs["selected"]]
    selected = next(row for row in runs["experiments"] if row["name"] == runs["selected"])
    test = read_json(metrics / "test_metrics.json")

    def save(figure, name):
        figure.savefig(target / f"{name}.png", dpi=150, bbox_inches="tight")
        plt.close(figure)

    for metric, title in (("accuracy", "Accuracy"), ("loss", "Cross-entropy loss")):
        figure, axis = plt.subplots(figsize=(7, 3.8))
        epochs = range(1, len(history[metric]) + 1)
        axis.plot(epochs, history[metric], label="Training (252)")
        axis.plot(epochs, history[f"val_{metric}"], label="Validation (54)")
        axis.axvline(selected["best_epoch"], color="0.5", linestyle="--", label="Restored epoch")
        axis.set(xlabel="Epoch", ylabel=title, title=f"BiLSTM learning curve · {title}")
        axis.grid(alpha=0.2)
        axis.legend()
        save(figure, f"training_{metric}")

    labels = test["labels"]
    matrix = np.array(test["confusion_matrix"])
    figure, axis = plt.subplots(figsize=(9.2, 7.6))
    image = axis.imshow(matrix, cmap="Blues", vmin=0)
    for row, col in zip(*np.nonzero(matrix), strict=True):
        axis.text(col, row, str(matrix[row, col]), ha="center", va="center",
                  color="white" if matrix[row, col] > matrix.max() / 2 else "black")
    axis.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    axis.set_yticks(range(len(labels)), labels)
    axis.set(xlabel="Predicted intent", ylabel="Reference intent",
             title=f"Frozen synthetic test · {test['count']} examples")
    figure.colorbar(image, ax=axis, label="Messages", shrink=0.75)
    save(figure, "confusion_matrix")

    figure, axis = plt.subplots(figsize=(7, 5))
    axis.barh(labels, [test["per_class"][label]["f1"] for label in labels], color="#277a65")
    axis.invert_yaxis()
    axis.set(xlabel="F1", xlim=(0, 1), title=f"Per-class F1 · synthetic test (n={test['count']})")
    save(figure, "per_class_f1")

    if len(runs["experiments"]) > 1:
        figure, axis = plt.subplots(figsize=(7, 3.5))
        axis.barh(
            [row["name"] for row in runs["experiments"]],
            [row["validation"]["macro"]["f1"] for row in runs["experiments"]],
            color="#277a65",
        )
        axis.axvline(runs["quality_target"], color="0.5", linestyle="--", label="Target")
        axis.set(xlim=(0, 1), xlabel="Macro F1", title="Model selection · validation (n=54)")
        axis.legend()
        save(figure, "model_comparison")
