"""Release checks against the actual versioned model and its evidence."""

import shutil

import numpy as np
import pytest

from src.ai.artifacts import ARTIFACT, DATA, METADATA, METRICS, ROOT, file_hash, read_json
from src.ai.inference import ArtifactError, load_model, predict_batch
from src.ai.vectorization import text_tensor


def test_selected_classifier_matches_presave_probabilities():
    metadata = read_json(ROOT / METADATA)
    probe = metadata["serialization_probe"]
    classifier = load_model()
    assert classifier is load_model()
    current = classifier.model(text_tensor(probe["texts"]), training=False).numpy()
    np.testing.assert_allclose(current, probe["scores_before_save"], rtol=0, atol=probe["atol"])
    predictions = predict_batch(["Need a dinner with leftover lentils.", "", "zzzykxx"])
    assert predictions[0].intent in metadata["label_mapping"]
    assert predictions[1].intent is None and predictions[1].low_confidence
    assert predictions[2].reason == "unknown_vocabulary"


def test_frozen_evaluation_identifies_the_shipped_model():
    metadata = read_json(ROOT / METADATA)
    test = read_json(ROOT / METRICS / "test_metrics.json")
    challenge = read_json(ROOT / METRICS / "challenge_metrics.json")
    assert test["count"] == 54 and challenge["count"] == 30
    assert file_hash(ROOT / DATA / "test.csv") == metadata["dataset_sha256"]["test"]
    assert test["dataset_sha256"] == metadata["dataset_sha256"]["test"]
    assert challenge["dataset_sha256"] == metadata["dataset_sha256"]["challenge"]
    for report in (test, challenge):
        assert file_hash(ROOT / ARTIFACT) == report["artifact_sha256"]
        assert file_hash(ROOT / METADATA) == report["metadata_sha256"]


def test_missing_and_corrupted_artifact_are_rejected(tmp_path):
    target = tmp_path / METADATA
    target.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / METADATA, target)
    with pytest.raises(ArtifactError, match="model artifact"):
        load_model(tmp_path)
    artifact = tmp_path / ARTIFACT
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"broken artifact")
    with pytest.raises(ArtifactError, match="SHA-256 mismatch"):
        load_model(tmp_path)
