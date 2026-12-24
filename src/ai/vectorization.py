"""Fixed intent IDs and a vocabulary learned from normalized training text."""

from collections.abc import Iterable, Mapping, Sequence

import keras
import numpy as np
import tensorflow as tf


class LabelCodec:
    def __init__(self, mapping: Mapping[str, int]):
        if (
            not mapping
            or any(not isinstance(key, str) or not key for key in mapping)
            or any(type(index) is not int for index in mapping.values())
            or set(mapping.values()) != set(range(len(mapping)))
        ):
            raise ValueError("Label mapping must contain unique contiguous integer IDs")
        self.labels = tuple(sorted(mapping, key=mapping.__getitem__))
        self.mapping = dict(mapping)

    def encode(self, labels: Iterable[str]) -> np.ndarray:
        try:
            return np.array([self.mapping[label] for label in labels], dtype=np.int32)
        except KeyError as exc:
            raise ValueError(f"Unknown intent label {exc.args[0]!r}") from exc

    def decode(self, index: int) -> str:
        if not 0 <= index < len(self.labels):
            raise ValueError(f"Invalid intent index {index}")
        return self.labels[index]


def text_tensor(texts: Sequence[str]) -> tf.Tensor:
    return tf.reshape(tf.constant(texts, dtype=tf.string), (-1, 1))


def adapt_vectorizer(
    training_texts: Sequence[str], *, max_tokens: int, length: int,
) -> keras.layers.TextVectorization:
    if not training_texts:
        raise ValueError("Training text is required for vocabulary adaptation")
    settings = {
        "max_tokens": max_tokens, "standardize": None, "split": "whitespace",
        "output_mode": "int", "output_sequence_length": length, "name": "vectorization",
    }
    vectorizer = keras.layers.TextVectorization(**settings)
    vectorizer.adapt(text_tensor(training_texts))
    # Serialize the learned IDs in Keras config instead of its locale-dependent asset.
    vocabulary = [str(token) for token in vectorizer.get_vocabulary()]
    return keras.layers.TextVectorization(vocabulary=vocabulary, **settings)
