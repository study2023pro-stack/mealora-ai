"""Verify the frozen Phase 05B bundle and its compatibility with the pilot."""

import shutil

import numpy as np

from scripts.ai import recovery
from scripts.data.intent_v031 import DATA_V031, RECEIPT
from src.ai.artifacts import DATA, ROOT, file_hash, model_paths, read_json
from src.ai.inference import load_model
from src.ai.vectorization import text_tensor


def test_training_split_reader_needs_no_heldout_files(tmp_path, monkeypatch):
    folder = tmp_path / DATA_V031
    folder.mkdir(parents=True)
    for name in ("train.csv", "validation.csv", "split_manifest.json"):
        shutil.copyfile(ROOT / DATA_V031 / name, folder / name)
    monkeypatch.setattr(recovery, "ROOT", tmp_path)
    train, validation = recovery.validation_data(DATA_V031)
    counts = read_json(folder / "split_manifest.json")["counts"]
    assert (len(train), len(validation)) == (counts["train"], counts["validation"])
    assert not {row["group_id"] for row in train} & {row["group_id"] for row in validation}


def test_both_model_versions_and_frozen_hashes():
    artifact, metadata = model_paths("0.3.1")
    record = read_json(ROOT / metadata)
    assert file_hash(ROOT / artifact) == record["artifact"]["sha256"]
    assert file_hash(ROOT / DATA / "test.csv") == (
        "d1b26edc6b4984a0be0b60c2bd779f80fe28dceb77b944c7b49975cbe0686edf"
    )
    for split, digest in read_json(ROOT / RECEIPT).items():
        assert file_hash(ROOT / DATA_V031 / f"{split}.csv") == record["dataset_sha256"][split] == digest
    pilot = load_model()
    candidate = load_model(version="0.3.1")
    assert (pilot.version, candidate.version) == ("0.3.0", "0.3.1")
    assert candidate.codec.labels == pilot.codec.labels
    probe = record["serialization_probe"]
    scores = candidate.model(text_tensor(probe["texts"]), training=False).numpy()
    np.testing.assert_allclose(scores, probe["scores_before_save"], rtol=0, atol=probe["atol"])
    valid, blank, oov = candidate.predict_batch(["What can I cook for lunch?", "", "zzzzzzzzzzzx"])
    assert valid.intent in candidate.codec.labels and valid.model_version == "0.3.1"
    assert blank.low_confidence and oov.low_confidence
