"""Build or verify the Phase 04 dataset snapshot from pinned local inputs."""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from scripts.data.quality import bar_figure, recipe_quality, text_lengths
from src.ai.dataset_splitting import PROPORTIONS, SEED, split_intents, verify_splits
from src.ai.preprocessing import NEAR_DUPLICATE_THRESHOLD, near_duplicates, normalize_text
from src.utils.data_validation import (
    INTENT_FIELDS, LABELS, PRICE_FIELDS, prepare_intents, prepare_recipe, validate_price,
)

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = "data/reference"
SOURCES = f"{REFERENCE}/dataset_sources.json"
INTENTS = "data/processed/intents"
RECIPES = "data/processed/recipes/recipes_clean.jsonl"
METRICS = "evaluation/metrics"
FIGURES = "evaluation/figures"
MANIFEST = f"{INTENTS}/split_manifest.json"
FROZEN_TEST = f"{REFERENCE}/frozen_intent_test.sha256"
TEST_SET = f"{INTENTS}/test.csv"
RAW_SOURCES = {
    "mealora_intents": "data/raw/intents/intents.csv",
    "mealora_challenge": "data/raw/intents/challenge.csv",
    "mealora_recipes": "data/raw/recipes/recipes.jsonl",
}
REFERENCE_FILES = {
    f"{REFERENCE}/ingredient_aliases.json", f"{REFERENCE}/dietary_rules.json",
    f"{REFERENCE}/ingredient_prices_mad.csv",
}


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _read_csv(content: bytes, fields: tuple[str, ...]) -> list[dict]:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8"), newline=""), strict=True)
    if tuple(reader.fieldnames or ()) != fields:
        raise ValueError(f"Unexpected CSV header. Expected {', '.join(fields)}")
    rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("CSV record does not match its header")
    return rows


def _csv_bytes(records: list[dict], fields: tuple[str, ...]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return stream.getvalue().encode("utf-8")


def _json_bytes(data: object) -> bytes:
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            + "\n").encode("utf-8")


def _load_inputs(root: Path) -> tuple[dict, dict[str, bytes]]:
    manifest_bytes = (root / SOURCES).read_bytes()
    manifest = json.loads(manifest_bytes)
    sources = manifest["sources"]
    if manifest["schema_version"] != "1.0" or set(sources) != set(RAW_SOURCES):
        raise ValueError("Unexpected provenance schema or accepted source IDs")
    evidence_fields = (
        "name", "publisher", "revision", "access_date", "license", "rights",
        "origin_type", "content_ownership", "source_url", "fields", "bytes",
    )
    for source_id, path in RAW_SOURCES.items():
        entry = sources[source_id]
        if entry["path"] != path or any(not entry.get(key) for key in evidence_fields):
            raise ValueError(f"Incomplete provenance: {source_id}")
        if entry["origin_type"] != "synthetic" or entry["downloaded"]:
            raise ValueError(f"Unexpected origin for {source_id}")
    references = manifest["references"]
    if set(references) != REFERENCE_FILES:
        raise ValueError("Unexpected reference input paths")
    pinned = {entry["path"]: entry for entry in sources.values()} | references
    inputs = {SOURCES: manifest_bytes}
    for path, entry in sorted(pinned.items()):
        content = (root / path).read_bytes()
        if sha256(content) != entry["sha256"] or len(content) != entry["bytes"]:
            raise ValueError(f"Source checksum or size mismatch: {path}")
        inputs[path] = content
    return sources, inputs


def _prepare_catalog(raw: list[dict], aliases: dict, rules: dict, source: dict) -> tuple:
    if len({r["recipe_id"] for r in raw}) != len(raw) or len({
        r["source_recipe_id"] for r in raw
    }) != len(raw):
        raise ValueError("Duplicate recipe ID or source recipe ID")
    catalog = []
    rejections: Counter[str] = Counter()
    seen = set()
    for item in sorted(raw, key=lambda row: row["recipe_id"]):
        try:
            recipe = prepare_recipe(item, aliases, rules, "mealora_recipes")
        except (KeyError, TypeError, ValueError) as error:
            rejections[f"invalid_recipe: {error}"] += 1
            continue
        key = (
            normalize_text(recipe["title"]),
            tuple(sorted(ingredient["normalized_name"] for ingredient in recipe["ingredients"])),
        )
        if key in seen:
            rejections["duplicate_recipe"] += 1
            continue
        seen.add(key)
        catalog.append(dict(recipe, license=source["license"], source_url=source["source_url"]))
    return catalog, dict(rejections)


def _price_references(inputs: dict[str, bytes], sources: dict, catalog: list[dict]) -> list:
    prices = _read_csv(inputs[f"{REFERENCE}/ingredient_prices_mad.csv"], PRICE_FIELDS)
    catalog_names = {item["normalized_name"] for row in catalog for item in row["ingredients"]}
    if len({row["ingredient_id"] for row in prices}) != len(prices):
        raise ValueError("Duplicate price reference ID")
    price_names = {row["ingredient_name"] for row in prices}
    if len(price_names) != len(prices) or not catalog_names <= price_names:
        raise ValueError("Price reference names must be unique and cover the catalog")
    for row in prices:
        validate_price(row, set(sources))
    return prices


def build_artifacts(root: Path = ROOT) -> dict[str, bytes]:
    """Calculate the release artifacts without making filesystem changes."""
    sources, inputs = _load_inputs(root)
    labels = set(LABELS)
    challenge_fields = INTENT_FIELDS + ("expected_action",)
    raw_intents = _read_csv(inputs[RAW_SOURCES["mealora_intents"]], INTENT_FIELDS)
    raw_challenge = _read_csv(inputs[RAW_SOURCES["mealora_challenge"]], challenge_fields)
    intents, intent_rejections = prepare_intents(raw_intents, labels, "mealora_intents")
    challenge, challenge_rejections = prepare_intents(
        raw_challenge, labels, "mealora_challenge", challenge=True,
    )
    if not challenge or challenge_rejections:
        raise ValueError(f"Invalid or empty challenge collection: {challenge_rejections}")
    texts = {row["sample_id"]: row["text_normalized"] for row in intents + challenge}
    if len(texts) != len(intents) + len(challenge):
        raise ValueError("Challenge sample ID overlaps supervised data")
    pairs = near_duplicates(texts)
    supervised_ids = {row["sample_id"] for row in intents}
    supervised_pairs = [(a, b, score) for a, b, score in pairs
                        if a in supervised_ids and b in supervised_ids]
    splits = split_intents(intents, supervised_pairs)
    overlap = verify_splits(splits | {"challenge": challenge}, pairs, labels)
    if sum(map(len, splits.values())) != len(intents):
        raise ValueError("Splits do not cover the clean intent dataset")

    recipe_data = inputs[RAW_SOURCES["mealora_recipes"]].decode("utf-8")
    raw_recipes = [json.loads(line) for line in recipe_data.splitlines()]
    aliases = json.loads(inputs[f"{REFERENCE}/ingredient_aliases.json"])
    rules = json.loads(inputs[f"{REFERENCE}/dietary_rules.json"])["ingredients"]
    catalog, recipe_rejections = _prepare_catalog(
        raw_recipes, aliases, rules, sources["mealora_recipes"],
    )
    if not catalog:
        raise ValueError("No valid recipes")
    prices = _price_references(inputs, sources, catalog)
    recipes_quality = recipe_quality(catalog, len(raw_recipes), recipe_rejections)
    train_lengths = text_lengths(splits["train"])
    quality = {
        "intents": {
            "raw_count": len(raw_intents),
            "valid_count": len(intents),
            "removed_count": sum(intent_rejections.values()),
            "rejections": intent_rejections,
            "classes": len(labels),
            "class_counts": dict(Counter(row["intent"] for row in intents)),
            "origins": dict(Counter(row["origin_type"] for row in intents)),
            "ambiguous_raw": sum(row["ambiguity_flag"] == "true" for row in raw_intents),
            "exact_duplicate_count": intent_rejections.get("exact_duplicate", 0),
            "normalized_duplicate_count": intent_rejections.get("normalized_duplicate", 0),
            "text_lengths": text_lengths(intents),
            "near_duplicate_count": len(supervised_pairs),
            "near_pairs": [[a, b, round(score, 4)] for a, b, score in supervised_pairs],
        },
        "challenge": {
            "raw_count": len(raw_challenge),
            "valid_count": len(challenge),
            "actions": dict(Counter(row["expected_action"] for row in challenge)),
            "origin": "synthetic",
            "internal_near_duplicate_count": len(pairs) - len(supervised_pairs),
        },
        "recipes": recipes_quality,
        "price_references": dict(Counter(row["price_type"] for row in prices)),
    }
    split_stats = {
        "counts": {name: len(rows) for name, rows in splits.items()},
        "class_counts": {name: dict(Counter(row["intent"] for row in rows))
                         for name, rows in splits.items()},
        "group_counts": {name: len({row["group_id"] for row in rows})
                         for name, rows in splits.items()},
        "pairwise_overlap": overlap,
        "train_text_lengths": train_lengths,
    }
    csv_fields = INTENT_FIELDS + ("text_normalized",)
    artifacts = {
        f"{INTENTS}/{name}.csv": _csv_bytes(rows, csv_fields)
        for name, rows in (splits | {"intents_clean": intents}).items()
    }
    artifacts[f"{INTENTS}/challenge.csv"] = _csv_bytes(
        challenge, challenge_fields + ("text_normalized",),
    )
    artifacts[f"{INTENTS}/label_mapping.json"] = _json_bytes(
        {label: index for index, label in enumerate(LABELS)},
    )
    artifacts[RECIPES] = "".join(
        json.dumps(r, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
        for r in catalog
    ).encode("utf-8")
    artifacts[f"{METRICS}/dataset_quality.json"] = _json_bytes(quality)
    artifacts[f"{METRICS}/split_statistics.json"] = _json_bytes(split_stats)
    completeness = {
        field.replace("_", " "): len(catalog) - missing
        for field, missing in recipes_quality["missing_values"].items()
    }
    artifacts.update({
        f"{FIGURES}/intent_classes.svg": bar_figure(
            "Intent examples per class", quality["intents"]["class_counts"],
        ),
        f"{FIGURES}/dataset_splits.svg": bar_figure("Supervised partitions", split_stats["counts"]),
        f"{FIGURES}/text_lengths.svg": bar_figure(
            "Message length (whitespace tokens)", dict(sorted(
                quality["intents"]["text_lengths"]["histogram"].items(),
            )),
        ),
        f"{FIGURES}/recipe_completeness.svg": bar_figure(
            "Recipe fields with known values", completeness, maximum=len(catalog),
        ),
    })
    artifacts[MANIFEST] = _json_bytes({
        "schema_version": "1.0",
        "pipeline_version": "0.2.0",
        "source_revisions": {key: value["revision"] for key, value in sources.items()},
        "seed": SEED,
        "requested_proportions": PROPORTIONS,
        "near_duplicate_threshold": NEAR_DUPLICATE_THRESHOLD,
        "inputs": {path: sha256(data) for path, data in inputs.items()},
        "outputs": {path: sha256(data) for path, data in artifacts.items()},
        "counts": split_stats["counts"] | {"challenge": len(challenge), "recipes": len(catalog)},
        "rejections": {"intents": intent_rejections, "recipes": recipe_rejections},
        "frozen_test_sha256": sha256(artifacts[TEST_SET]),
    })
    return artifacts


def run(root: Path, *, check: bool) -> None:
    artifacts = build_artifacts(root)
    frozen = (root / FROZEN_TEST).read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[a-f0-9]{64}", frozen) or sha256(artifacts[TEST_SET]) != frozen:
        raise ValueError("Frozen test checksum mismatch. No files were written.")
    for name, data in artifacts.items():
        path = root / name
        if path.is_file() and path.read_bytes() == data:
            continue
        if check:
            raise ValueError(f"Missing or nonreproducible output: {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as handle:
            handle.write(data)
        temp = Path(handle.name)
        try:
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    mode = "Verified" if check else "Built"
    counts = json.loads(artifacts[MANIFEST])["counts"]
    print(f"{mode} {len(artifacts)} artifacts. Counts: {json.dumps(counts, sort_keys=True)}")
    print(f"Frozen test SHA-256: {frozen}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Project checkout to use")
    parser.add_argument("--check", action="store_true", help="Verify outputs without writing")
    args = parser.parse_args()
    try:
        run(args.root, check=args.check)
    except (KeyError, OSError, TypeError, ValueError, csv.Error) as error:
        print(f"Dataset pipeline failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
