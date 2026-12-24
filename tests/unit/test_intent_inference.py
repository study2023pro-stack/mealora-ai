"""Validation of inference inputs and the trusted artifact contract."""

import json

import numpy as np
import pytest
import tensorflow as tf

from src.ai.inference import ArtifactError, IntentClassifier, load_model
from src.ai.model import ModelConfig, build_model
from src.ai.vectorization import LabelCodec, adapt_vectorizer


def test_prediction_input_contract():
    vectorizer = adapt_vectorizer(["hello there", "bye now"], max_tokens=20, length=4)
    model = build_model(vectorizer, 2, ModelConfig(embedding_dim=4, lstm_units=3))
    classifier = IntentClassifier(model, LabelCodec({"a": 0, "b": 1}), 0.99, "fixture")
    empty, known, unknown = classifier.predict_batch([" \t", "Ｈello there", "zzzx"])
    assert empty.intent is None and empty.probability is None
    assert empty.reason == "empty" and empty.low_confidence
    assert known.intent == known.top_k[0].intent and known.low_confidence
    assert known.reason == "below_threshold"
    assert unknown.reason == "unknown_vocabulary" and unknown.low_confidence
    assert unknown.model_version == "fixture"
    assert np.isclose(sum(item.probability for item in known.top_k), 1.0)
    assert classifier.predict_batch([]) == []
    with pytest.raises(ValueError, match="string"):
        classifier.predict_intent(42)
    with pytest.raises(ValueError, match="sequence"):
        classifier.predict_batch("hello")
    with pytest.raises(ValueError, match="top_k"):
        classifier.predict_intent("hello", top_k=0)


def test_missing_metadata_is_an_explicit_artifact_error(tmp_path):
    with pytest.raises(ArtifactError, match="metadata"):
        load_model(tmp_path)
    metadata = tmp_path / "models/metadata/model_metadata.json"
    metadata.parent.mkdir(parents=True)
    metadata.write_text(json.dumps({"version": "unknown"}), encoding="utf-8")
    with pytest.raises(ArtifactError, match="metadata"):
        load_model(tmp_path)
