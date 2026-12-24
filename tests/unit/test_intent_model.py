"""Contracts for Mealora's text and classifier stages."""

import numpy as np
import pytest
import tensorflow as tf

from src.ai.model import ModelConfig, build_model
from src.ai.preprocessing import normalize_text
from src.ai.vectorization import LabelCodec, adapt_vectorizer


def test_vocabulary_padding_truncation_and_unicode():
    text = normalize_text("ＮＯ １２ MAD, ½ kg.")
    assert text == "no 12 mad, 1⁄2 kg."
    layer = adapt_vectorizer([text, "fish eggs"], max_tokens=20, length=4)
    vocab = layer.get_vocabulary()
    assert vocab[:2] == ["", "[UNK]"]
    assert "heldout" not in vocab
    rows = layer(tf.constant([["no 12 mad, 1⁄2 kg."], ["heldout"], [" "], [""]]))
    assert rows.numpy().tolist() == [
        [vocab.index(word) for word in ("no", "12", "mad,", "1⁄2")],
        [1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0],
    ]


def test_label_codec_uses_numeric_order():
    codec = LabelCodec({"z": 0, "a": 1})
    assert codec.labels == ("z", "a")
    assert codec.encode(["a", "z"]).tolist() == [1, 0]
    assert codec.decode(0) == "z"
    with pytest.raises(ValueError, match="contiguous"):
        LabelCodec({"one": 0, "two": 0})
    with pytest.raises(ValueError, match="contiguous"):
        LabelCodec({"one": False})
    with pytest.raises(ValueError, match="label"):
        codec.encode(["unknown"])
    with pytest.raises(ValueError, match="index"):
        codec.decode(-1)


def test_model_trains_and_reloads(tmp_path):
    tf.keras.utils.set_random_seed(42)
    vectorizer = adapt_vectorizer(["hello there 👋", "bye now"], max_tokens=20, length=4)
    model = build_model(vectorizer, 2, ModelConfig(embedding_dim=4, lstm_units=3))
    inputs = tf.constant([["hello there 👋"], ["bye now"]])
    labels = tf.constant([0, 1])
    before = model(inputs, training=False).numpy()
    training = model.train_on_batch(inputs, labels, return_dict=True)
    after = model(inputs, training=False).numpy()
    assert np.isfinite(training["loss"])
    assert not np.allclose(before, after)
    assert model.input_shape == (None, 1)
    assert model.output_shape == (None, 2)
    assert model.get_layer("embedding").mask_zero
    assert isinstance(model.get_layer("bilstm"), tf.keras.layers.Bidirectional)
    assert np.all(after >= 0)
    np.testing.assert_allclose(after.sum(axis=1), 1, atol=1e-6)
    embedding = model.get_layer("embedding")
    weights = embedding.get_weights()[0]
    weights[0] = 100.0
    embedding.set_weights([weights])
    np.testing.assert_allclose(model(inputs, training=False), after, atol=1e-6, rtol=0)
    path = tmp_path / "tiny.keras"
    model.save(path)
    restored = tf.keras.models.load_model(path, compile=False, safe_mode=True)
    assert restored.get_layer("vectorization").get_vocabulary() == vectorizer.get_vocabulary()
    np.testing.assert_allclose(restored(inputs, training=False), after, atol=1e-6, rtol=0)
