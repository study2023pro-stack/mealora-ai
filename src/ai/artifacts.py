"""Paths and integrity checks shared by training, evaluation and inference."""

import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = "0.3.0"
DATA = Path("data/processed/intents")
FROZEN_RECEIPT = Path("data/reference/frozen_intent_test.sha256")
ARTIFACT = Path(f"models/artifacts/mealora_intent_bilstm_v{VERSION}.keras")
METADATA = Path("models/metadata/model_metadata.json")
METRICS = Path("evaluation/metrics")
PREDICTIONS = Path("evaluation/predictions")
FIGURES = Path("evaluation/figures")


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )


def checked_split(
    root: Path, name: str, manifest: dict, *, data_dir: Path = DATA,
) -> tuple[list[dict], str]:
    relative = data_dir / f"{name}.csv"
    payload = (root / relative).read_bytes()
    checksum = hashlib.sha256(payload).hexdigest()
    if checksum != manifest["outputs"][relative.as_posix()]:
        raise ValueError(f"Dataset checksum mismatch for {name}")
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8"))))
    if len(rows) != manifest["counts"][name]:
        raise ValueError(f"Dataset row count mismatch for {name}")
    return rows, checksum


def model_paths(version: str) -> tuple[Path, Path]:
    if version == VERSION:
        return ARTIFACT, METADATA
    if version == "0.3.1":
        return (
            Path("models/artifacts/mealora_intent_bilstm_v0.3.1.keras"),
            Path("models/metadata/model_metadata_v0.3.1.json"),
        )
    raise ValueError(f"Unsupported intent model version {version!r}")
