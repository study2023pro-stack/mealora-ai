"""Demonstrate trained intent inference or verify a fresh-process reload."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from src.ai.artifacts import METADATA, ROOT, read_json
from src.ai.inference import load_model
from src.ai.vectorization import text_tensor

SAMPLES = [
    "Which dinner can I make with the leftover lentils in my fridge?",
    "Plan seven days of meals for the coming week.",
    "Could you help me keep my groceries within 160 MAD?",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=ROOT)
    parser.add_argument("--verify-reload", action="store_true")
    parser.add_argument("texts", nargs="*")
    args = parser.parse_args()
    classifier = load_model(args.bundle)
    if args.verify_reload:
        probe = read_json(args.bundle / METADATA)["serialization_probe"]
        scores = classifier.model(text_tensor(probe["texts"]), training=False).numpy()
        expected = np.array(probe["scores_before_save"])
        np.testing.assert_allclose(scores, expected, rtol=0, atol=probe["atol"])
        print(f"Fresh-process reload max absolute difference: {np.abs(scores - expected).max():.9g}")
    else:
        texts = args.texts or SAMPLES
        predictions = classifier.predict_batch(texts)
        print(json.dumps([
            {"text": text, **asdict(result)}
            for text, result in zip(texts, predictions, strict=True)
        ], indent=2))


if __name__ == "__main__":
    main()
