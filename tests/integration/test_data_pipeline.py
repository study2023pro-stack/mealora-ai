import csv
import json
from pathlib import Path

import pytest

from scripts.data.pipeline import (
    FROZEN_TEST, INTENTS, MANIFEST, RAW_SOURCES, RECIPES, ROOT, SOURCES,
    TEST_SET, build_artifacts, run, sha256,
)
from src.utils.data_validation import LABELS


def test_committed_artifacts_match_pinned_inputs_and_frozen_test():
    artifacts = build_artifacts(ROOT)
    manifest = json.loads(artifacts[MANIFEST])
    assert sha256(artifacts[TEST_SET]) == (ROOT / FROZEN_TEST).read_text().strip()
    assert all(sha256(artifacts[name]) == digest
               for name, digest in manifest["outputs"].items())
    run(ROOT, check=True)


def test_splits_have_full_class_coverage_and_challenge_excluded():
    def load(name):
        with (ROOT / INTENTS / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    train, validation, test, challenge = map(load, ["train", "validation", "test", "challenge"])
    for split in (train, validation, test):
        assert {row["intent"] for row in split} == set(LABELS)
        assert not ({row["sample_id"] for row in split} & {row["sample_id"] for row in challenge})
    assert {row["expected_action"] for row in challenge} == {
        "classify", "clarify", "unsupported", "out_of_domain",
    }
    assert {row["intent"] for row in challenge if row["expected_action"] == "classify"} == set(LABELS)


def test_recipe_catalog_covers_meal_types_with_no_imputed_nutrition_or_prices():
    rows = [json.loads(r) for r in (ROOT / RECIPES).read_text(encoding="utf-8").splitlines()]
    assert {row["meal_type"] for row in rows} == {"breakfast", "lunch", "dinner"}
    assert all(row["nutrition"] is row["estimated_cost_mad"] is None for row in rows)
    assert any("vegan" in row["dietary_tags"] for row in rows)
    assert any("peanuts" in row["allergen_flags"] for row in rows)


def test_pipeline_rejects_tampered_source_before_writing(tmp_path: Path):
    manifest = json.loads((ROOT / SOURCES).read_text(encoding="utf-8"))
    paths = [SOURCES, *RAW_SOURCES.values(), *manifest["references"]]
    for path in paths:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / path).read_bytes())
    path = tmp_path / RAW_SOURCES["mealora_intents"]
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Source checksum"):
        run(tmp_path, check=False)
    assert not (tmp_path / TEST_SET).exists()
