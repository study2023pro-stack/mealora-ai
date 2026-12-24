"""Compact bidirectional recurrent network for English meal intents."""

from dataclasses import dataclass

import keras


@dataclass(frozen=True)
class ModelConfig:
    max_tokens: int = 2000
    sequence_length: int = 32
    embedding_dim: int = 64
    lstm_units: int = 32
    dense_units: int = 32
    dropout: float = 0.30
    learning_rate: float = 0.001
    batch_size: int = 16
    max_epochs: int = 40
    patience: int = 5
    seed: int = 42


def build_model(
    vectorizer: keras.layers.TextVectorization, num_labels: int, config: ModelConfig,
) -> keras.Model:
    text = keras.Input(shape=(1,), dtype="string", name="normalized_text")
    tokens = vectorizer(text)
    embedded = keras.layers.Embedding(
        vectorizer.vocabulary_size(), config.embedding_dim,
        mask_zero=True, name="embedding",
    )(tokens)
    encoded = keras.layers.Bidirectional(
        keras.layers.LSTM(config.lstm_units), name="bilstm",
    )(embedded)
    hidden = keras.layers.Dense(config.dense_units, activation="relu", name="hidden")(
        encoded,
    )
    regularized = keras.layers.Dropout(config.dropout, name="dropout")(hidden)
    output = keras.layers.Dense(num_labels, activation="softmax", name="intent")(
        regularized,
    )
    model = keras.Model(text, output, name="mealora_intent_bilstm")
    model.compile(
        optimizer=keras.optimizers.Adam(config.learning_rate),
        loss=keras.losses.SparseCategoricalCrossentropy(),
        metrics=[keras.metrics.SparseCategoricalAccuracy(name="accuracy")],
    )
    return model
