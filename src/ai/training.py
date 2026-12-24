"""Train and freeze an experiment using the training and validation splits."""

import platform
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter

import keras
import numpy as np
import sklearn
import tensorflow as tf

from src.ai.artifacts import (
    DATA, METRICS, VERSION, checked_split, file_hash, model_paths, read_json, write_json,
)
from src.ai.inference import load_model, scores_for_texts
from src.ai.metrics import classification_metrics, select_threshold
from src.ai.model import ModelConfig, build_model
from src.ai.vectorization import LabelCodec, adapt_vectorizer, text_tensor

QUALITY_TARGET = 0.75
RELOAD_ATOL = 1e-6
EXAMPLES = ("without butter on my plate", "could you make a menu for seven days?")


def _dataset(texts, labels, config: ModelConfig, *, shuffle: bool = False):
    dataset = tf.data.Dataset.from_tensor_slices((text_tensor(texts), labels))
    if shuffle:
        dataset = dataset.shuffle(
            len(texts), seed=config.seed, reshuffle_each_iteration=True,
        )
    settings = tf.data.Options()
    settings.threading.private_threadpool_size = 2
    settings.threading.max_intra_op_parallelism = 1
    settings.deterministic = True
    return dataset.batch(config.batch_size).with_options(settings)


def _fit_experiment(name, rationale, config, train, validation, codec):
    keras.utils.set_random_seed(config.seed)
    train_text, train_labels = train
    validation_text, validation_labels = validation
    vectorizer = adapt_vectorizer(
        train_text, max_tokens=config.max_tokens, length=config.sequence_length,
    )
    model = build_model(vectorizer, len(codec.labels), config)
    train_data = _dataset(train_text, train_labels, config, shuffle=True)
    validation_data = _dataset(validation_text, validation_labels, config)
    started = perf_counter()
    stopping = keras.callbacks.EarlyStopping(
        monitor="val_loss", patience=config.patience, restore_best_weights=True,
    )
    fit = model.fit(
        train_data, validation_data=validation_data, epochs=config.max_epochs,
        callbacks=[stopping], shuffle=False, verbose=0,
    )
    elapsed = perf_counter() - started
    train_metrics = model.evaluate(train_data, verbose=0, return_dict=True)
    validation_metrics = model.evaluate(validation_data, verbose=0, return_dict=True)
    scores, known = scores_for_texts(model, validation_text)
    report = classification_metrics(validation_labels, scores, codec.labels)
    return model, scores, known, {
        "name": name, "candidate_rationale": rationale, "config": asdict(config),
        "epochs": len(fit.epoch), "best_epoch": int(stopping.best_epoch) + 1,
        "training_seconds": elapsed, "training": train_metrics,
        "validation": {"loss": validation_metrics["loss"], **report},
    }, fit.history


def train_and_freeze(
    root: Path, output: Path, *, data_dir: Path = DATA, version: str = VERSION,
    configurations=None, threshold_policy=select_threshold,
) -> dict:
    """Write an independently evaluable bundle into a fresh directory."""
    output.mkdir(parents=True, exist_ok=False)
    manifest = read_json(root / data_dir / "split_manifest.json")
    codec = LabelCodec(read_json(root / DATA / "label_mapping.json"))
    train_rows, train_hash = checked_split(root, "train", manifest, data_dir=data_dir)
    val_rows, val_hash = checked_split(root, "validation", manifest, data_dir=data_dir)
    train = (
        [row["text_normalized"] for row in train_rows],
        codec.encode(row["intent"] for row in train_rows),
    )
    validation = (
        [row["text_normalized"] for row in val_rows],
        codec.encode(row["intent"] for row in val_rows),
    )
    lengths = np.array([len(text.split()) for text in train[0]])
    length_summary = {
        "min": int(lengths.min()), "max": int(lengths.max()), "mean": float(lengths.mean()),
        "median": float(np.median(lengths)), "p95": float(np.percentile(lengths, 95)),
    }
    # Round to the next multiple of eight and retain at least one extra token.
    config = ModelConfig(sequence_length=max(8, (int(lengths.max()) // 8 + 1) * 8))
    configs = [
        ("bilstm_initial", "Compact baseline with the proposed Adam learning rate.", config),
        (
            "bilstm_faster_adam",
            "Test faster embedding and recurrent updates within the 40-epoch limit.",
            replace(config, learning_rate=0.003),
        ),
        (
            "bilstm_wider",
            "Test whether additional recurrent and dense capacity helps class separation.",
            replace(config, lstm_units=48, dense_units=48, learning_rate=0.003),
        ),
    ]
    if configurations is not None:
        configs = configurations(config)
    tf.config.experimental.enable_op_determinism()
    experiments = []
    histories = {}
    best = None
    with tf.device("/CPU:0"):
        for name, rationale, candidate in configs:
            model, scores, known, report, histories[name] = _fit_experiment(
                name, rationale, candidate, train, validation, codec,
            )
            experiments.append(report)
            macro_f1 = report["validation"]["macro"]["f1"]
            rank = (macro_f1, -report["validation"]["loss"], -model.count_params())
            if best is None or rank > best[0]:
                best = rank, model, scores, known, report
            print(f"{name}: epochs={report['epochs']}, validation macro F1={macro_f1:.4f}")
            if macro_f1 >= QUALITY_TARGET and configurations is None:
                break

    _, model, scores, known, selected = best
    policy = threshold_policy(validation[1], scores, known)
    experiment_results = {
        "selection": "Highest restored validation macro F1, then lower validation loss "
                     "and fewer model parameters.",
        "quality_target": QUALITY_TARGET, "selected": selected["name"],
        "experiments": experiments,
        "validation_errors": [
            {"sample_id": row["sample_id"], "expected": row["intent"],
             "predicted": codec.decode(int(index))}
            for row, index in zip(val_rows, scores.argmax(axis=1), strict=True)
            if codec.decode(int(index)) != row["intent"]
        ],
    }
    write_json(output / METRICS / "training_history.json", histories)
    write_json(output / METRICS / "experiment_results.json", experiment_results)
    probe_inputs = text_tensor(EXAMPLES)
    expected = model(probe_inputs, training=False).numpy()
    artifact_path, metadata_path = model_paths(version)
    path = output / artifact_path
    path.parent.mkdir(parents=True)
    model.save(path)
    summary: list[str] = []
    model.summary(print_fn=summary.append, show_trainable=True)
    summary_path = output / "models/metadata/model_summary.txt"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        "\n".join(summary).rstrip() + "\n", encoding="utf-8", newline="\n",
    )
    vocabulary = model.get_layer("vectorization")
    metadata = {
        "schema_version": 1, "version": version, "architecture": model.name,
        "artifact": {
            "path": artifact_path.as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size,
        },
        "framework": {
            "python": platform.python_version(), "platform": platform.platform(),
            "tensorflow": tf.__version__, "keras": keras.__version__, "numpy": np.__version__,
            "scikit_learn": sklearn.__version__, "training_device": "CPU:0",
            "physical_devices": [device.name for device in tf.config.list_physical_devices()],
        },
        "label_mapping": codec.mapping,
        "config": selected["config"],
        "input_shape": list(model.input_shape), "output_shape": list(model.output_shape),
        "parameters": {
            "trainable": sum(int(np.prod(weight.shape)) for weight in model.trainable_weights),
            "non_trainable": sum(
                int(np.prod(weight.shape)) for weight in model.non_trainable_weights
            ),
        },
        "preprocessing": {
            "normalizer": "src.ai.preprocessing.normalize_text",
            "training_column": "text_normalized", "standardize": None,
            "split": "whitespace", "output_mode": "int", "padding": "right",
            "truncation": "right", "padding_mask": True,
        },
        "vocabulary": {
            "size": vocabulary.vocabulary_size(), "source": "train.csv",
            "storage": "Keras TextVectorization layer configuration",
            "padding_index": 0, "oov_index": 1, "training_lengths": length_summary,
        },
        "dataset_sha256": {
            "train": train_hash, "validation": val_hash,
            "test": manifest["frozen_test_sha256"],
            "challenge": manifest["outputs"][(data_dir / "challenge.csv").as_posix()],
        },
        "confidence": policy, "selected_experiment": selected["name"],
        "evaluation": {
            "test": (METRICS / "test_metrics.json").as_posix(),
            "challenge": (METRICS / "challenge_metrics.json").as_posix(),
        },
        "serialization_probe": {
            "texts": list(EXAMPLES), "scores_before_save": expected.tolist(), "atol": RELOAD_ATOL,
        },
    }
    if version != VERSION:
        metadata["dataset_path"] = data_dir.as_posix()
        metadata["evaluation"] = {
            split: (METRICS / f"v{version}" / f"{split}_metrics.json").as_posix()
            for split in ("test", "challenge")
        }
    write_json(output / metadata_path, metadata)
    restored = load_model(output, version=version).model(probe_inputs, training=False).numpy()
    np.testing.assert_allclose(restored, expected, rtol=0, atol=RELOAD_ATOL)
    experiment_results["reload_max_abs_difference"] = float(np.max(np.abs(restored - expected)))
    write_json(output / METRICS / "experiment_results.json", experiment_results)
    return metadata
