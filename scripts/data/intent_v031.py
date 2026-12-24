"""Freeze or verify the Phase 05B synthetic intent corpus."""

import argparse
import csv
from collections import Counter
from hashlib import sha256
from io import StringIO
from pathlib import Path

from src.ai.artifacts import DATA, ROOT, checked_split, file_hash, read_json, write_json
from src.ai.preprocessing import near_duplicates, normalize_text

RAW = Path("data/raw/intents_v031")
DATA_V031 = Path("data/processed/intents_v031")
RECEIPT = Path("data/reference/frozen_intent_v031.json")
SPLITS = ("train", "validation", "test", "challenge")
FIELDS = ("sample_id", "group_id", "template_family", "intent", "text",
          "text_normalized", "origin", "expected_action")
THRESHOLD = 0.84


def row(group, number, label, text, origin, action="classify"):
    return dict(zip(FIELDS, (f"{group}-{number:02}", group, group, label, text,
                             normalize_text(text), origin, action), strict=True))


def build(root: Path):
    mapping = read_json(root / DATA / "label_mapping.json")
    original_manifest = read_json(root / DATA / "split_manifest.json")
    original = {
        name: checked_split(root, name, original_manifest)[0] for name in SPLITS
    }
    families = read_json(root / RAW / "train_families.json")
    reserved = read_json(root / RAW / "reserved.json")
    authored = {name: [] for name in SPLITS}
    for intent in mapping:
        for index, (frame, fills) in enumerate(families[intent], 1):
            group = f"b-train-{intent}-{index:02}"
            authored["train"].extend(
                row(group, i, intent, frame.format(fill), "synthetic_family")
                for i, fill in enumerate(fills, 1)
            )
        for name in ("validation", "test"):
            authored[name].extend(
                row(f"b-{name}-{intent}-{i:02}", 1, intent, text, "synthetic_direct")
                for i, text in enumerate(reserved[name][intent], 1)
            )
    for i, (action, intent, text) in enumerate(reserved["challenge"], 1):
        if action not in {"classify", "clarify", "unsupported", "out_of_domain"}:
            raise ValueError(f"Invalid action {action}")
        if (intent not in mapping if action == "classify" else bool(intent)):
            raise ValueError(f"Invalid label for challenge action {action}: {intent}")
        authored["challenge"].append(
            row(f"b-challenge-{i:02}", 1, intent, text, "synthetic_direct", action)
        )

    # Audit code reads the original frozen files. The authoring inputs and trainer
    # do not use those texts. Original training rows are deliberately retained.
    combined = {f"original-{r['sample_id']}": r for rows in original.values() for r in rows}
    old_ids = set(combined)
    for rows in authored.values():
        for sample in rows:
            key = sample["sample_id"]
            if key in combined:
                raise ValueError(f"Duplicate sample ID {key}")
            combined[key] = sample
    text_by_id = {key: sample["text_normalized"] for key, sample in combined.items()}
    neighbors: dict[str, set[str]] = {key: set() for key in combined}
    for left, right, _ in near_duplicates(text_by_id, THRESHOLD):
        neighbors[left].add(right)
        neighbors[right].add(left)

    accepted = {name: [] for name in SPLITS}
    accepted["train"] = [
        {**{key: old[key] for key in FIELDS if key in old}, "origin": "phase04_train",
         "expected_action": "classify"} for old in original["train"]
    ]
    used = old_ids.copy()
    seen_text = {text_by_id[key] for key in used}
    rejected = Counter()
    sibling_pairs = 0
    for split, rows in authored.items():
        for sample in rows:
            key = sample["sample_id"]
            text = sample["text_normalized"]
            related = neighbors[key] & used
            if text in seen_text or any(
                combined[other]["group_id"] != sample["group_id"] for other in related
            ):
                rejected[split] += 1
                continue
            sibling_pairs += len(related)
            accepted[split].append(sample)
            used.add(key)
            seen_text.add(text)

    for name in ("train", "validation", "test"):
        if {sample["intent"] for sample in accepted[name]} != set(mapping):
            raise ValueError(f"{name} lost intent coverage")
    for field in ("sample_id", "group_id", "template_family", "text_normalized"):
        seen = set()
        for rows in accepted.values():
            values = {sample[field] for sample in rows}
            if values & seen:
                raise ValueError(f"Cross-split overlap for {field}")
            seen.update(values)
    payloads = {}
    for name, rows in accepted.items():
        stream = StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        payloads[DATA_V031 / f"{name}.csv"] = stream.getvalue().encode("utf-8")
    hashes = {path.as_posix(): sha256(payload).hexdigest() for path, payload in payloads.items()}
    manifest = {
        "schema": 1, "version": "0.3.1",
        "split_method": "Preassigned whole authored families; no random partition or split seed",
        "audit_priority": list(SPLITS),
        "near_duplicate_method": "Character trigram Dice",
        "near_duplicate_threshold": THRESHOLD,
        "retained_within_family_near_pairs": sibling_pairs,
        "cross_split_overlap": {"sample": 0, "group": 0, "template": 0,
                                "normalized_text": 0, "detected_near_pairs": 0},
        "new_vs_original_normalized_or_detected_near_pairs": 0,
        "original_train_reused": len(original["train"]),
        "authored": {name: len(rows) for name, rows in authored.items()},
        "rejected": dict(rejected),
        "counts": {name: len(rows) for name, rows in accepted.items()},
        "class_counts": {name: dict(Counter(r["intent"] for r in rows if r["intent"]))
                         for name, rows in accepted.items()},
        "challenge_actions": dict(Counter(r["expected_action"] for r in accepted["challenge"])),
        "sources": {
            path.as_posix(): file_hash(root / path)
            for path in (RAW / "train_families.json", RAW / "reserved.json",
                         DATA / "split_manifest.json", DATA / "label_mapping.json")
        },
        "outputs": hashes,
        "frozen_test_sha256": hashes[(DATA_V031 / "test.csv").as_posix()],
    }
    receipt = {name: hashes[(DATA_V031 / f"{name}.csv").as_posix()]
               for name in ("test", "challenge")}
    return payloads, manifest, receipt


def run(root: Path, *, check: bool):
    folder = root / DATA_V031
    payloads, manifest, receipt = build(root)
    if check:
        if (read_json(folder / "split_manifest.json") != manifest
                or read_json(root / RECEIPT) != receipt
                or any((root / path).read_bytes() != data for path, data in payloads.items())):
            raise ValueError("Phase 05B dataset does not match its frozen build")
    else:
        if folder.exists() or (root / RECEIPT).exists():
            raise FileExistsError("Phase 05B dataset is already frozen")
        folder.mkdir()
        for path, data in payloads.items():
            (root / path).write_bytes(data)
        write_json(folder / "split_manifest.json", manifest)
        write_json(root / RECEIPT, receipt)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest = run(ROOT, check=args.check)
    print(manifest["counts"], "quarantined:", manifest["rejected"])
    print("Frozen test SHA-256:", manifest["frozen_test_sha256"])
