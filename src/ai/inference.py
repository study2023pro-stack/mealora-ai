"""Reusable inference for the trusted, versioned Mealora intent classifier."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import keras
import numpy as np

from src.ai.artifacts import DATA, ROOT, VERSION, file_hash, model_paths, read_json
from src.ai.preprocessing import normalize_text
from src.ai.vectorization import LabelCodec, text_tensor


class ArtifactError(RuntimeError):
    """The expected model or its metadata could not be verified and loaded."""


@dataclass(frozen=True)
class IntentScore:
    intent: str
    probability: float


@dataclass(frozen=True)
class IntentPrediction:
    intent: str | None
    probability: float | None
    top_k: tuple[IntentScore, ...]
    low_confidence: bool
    model_version: str
    reason: str | None = None


def scores_for_texts(model: keras.Model, texts: Sequence[str]) -> tuple[np.ndarray, np.ndarray]:
    tensor = text_tensor(texts)
    scores = model(tensor, training=False).numpy()
    tokens = model.get_layer("vectorization")(tensor).numpy()
    return scores, np.any(tokens > 1, axis=1)


class IntentClassifier:
    def __init__(
        self, model: keras.Model, codec: LabelCodec, threshold: float, version: str,
    ):
        self.model = model
        self.codec = codec
        self.threshold = threshold
        self.version = version

    def predict_intent(self, text: str, *, top_k: int = 3) -> IntentPrediction:
        return self.predict_batch([text], top_k=top_k)[0]

    def predict_batch(
        self, texts: Sequence[str], *, top_k: int = 3,
    ) -> list[IntentPrediction]:
        if not isinstance(texts, Sequence) or isinstance(texts, (str, bytes)):
            raise ValueError("Expected a sequence of text strings")
        if type(top_k) is not int or top_k < 1:
            raise ValueError("top_k must be a positive integer")
        valid: dict[int, str] = {}
        empty = IntentPrediction(None, None, (), True, self.version, "empty")
        results = [empty] * len(texts)
        for index, text in enumerate(texts):
            if not isinstance(text, str):
                raise ValueError(f"Text at index {index} must be a string")
            try:
                valid[index] = normalize_text(text)
            except ValueError:
                continue
        if valid:
            scores, known = scores_for_texts(self.model, list(valid.values()))
            for index, score, has_known_word in zip(valid, scores, known, strict=True):
                order = np.argsort(-score, kind="stable")[:top_k]
                ranked = tuple(
                    IntentScore(self.codec.decode(int(i)), float(score[i])) for i in order
                )
                best = ranked[0]
                reason = None
                if not has_known_word:
                    reason = "unknown_vocabulary"
                elif best.probability < self.threshold:
                    reason = "below_threshold"
                results[index] = IntentPrediction(
                    best.intent, best.probability, ranked, reason is not None,
                    self.version, reason,
                )
        return results


def load_model(bundle: Path = ROOT, *, version: str = VERSION) -> IntentClassifier:
    """Load once per resolved bundle path within the current process."""
    return _load_verified(Path(bundle).resolve(), version)


@lru_cache(maxsize=4)
def _load_verified(bundle: Path, version: str) -> IntentClassifier:
    try:
        artifact_path, metadata_path = model_paths(version)
        metadata = read_json(bundle / metadata_path)
        codec = LabelCodec(metadata["label_mapping"])
        expected = read_json(ROOT / DATA / "label_mapping.json")
        threshold = metadata["confidence"]["selected"]["threshold"]
        if (
            metadata["version"] != version or metadata["schema_version"] != 1
            or metadata["artifact"]["path"] != artifact_path.as_posix()
            or codec.mapping != expected
            or type(threshold) not in (float, int) or not 0 < threshold <= 1
            or type(metadata["config"]["sequence_length"]) is not int
            or type(metadata["vocabulary"]["size"]) is not int
        ):
            raise ValueError("Unsupported version, mapping, or confidence/shape settings")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ArtifactError(f"Invalid or missing model metadata in {bundle}: {exc}") from exc
    path = bundle / artifact_path
    try:
        if file_hash(path) != metadata["artifact"]["sha256"]:
            raise ValueError("Artifact SHA-256 mismatch")
        model = keras.saving.load_model(path, safe_mode=True, compile=False)
        vectorizer = model.get_layer("vectorization")
        if (
            model.input_shape != (None, 1) or model.input.dtype != "string"
            or model.output_shape != (None, len(codec.labels))
            or vectorizer.vocabulary_size() != metadata["vocabulary"]["size"]
            or vectorizer.get_config()["output_sequence_length"]
            != metadata["config"]["sequence_length"]
        ):
            raise ValueError("Model input, output, or vocabulary does not match metadata")
    except Exception as exc:
        raise ArtifactError(f"Unable to verify or load model artifact {path}: {exc}") from exc
    return IntentClassifier(model, codec, float(threshold), version)


def predict_intent(text: str, *, top_k: int = 3) -> IntentPrediction:
    return load_model().predict_intent(text, top_k=top_k)


def predict_batch(texts: Sequence[str], *, top_k: int = 3) -> list[IntentPrediction]:
    return load_model().predict_batch(texts, top_k=top_k)
