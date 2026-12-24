"""Keep source families and detected lexical matches together."""

from collections import defaultdict
from itertools import combinations
from random import Random

PROPORTIONS = {"train": 0.70, "validation": 0.15, "test": 0.15}
SEED = 42


def split_intents(
    rows: list[dict], near_pairs: list[tuple[str, str, float]], seed: int = SEED,
) -> dict[str, list[dict]]:
    """Assign whole components per label, minimizing remaining row imbalances."""
    by_id = {row["sample_id"]: row for row in rows}
    parent = {key: key for key in by_id}

    def root(key: str) -> str:
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def join(left: str, right: str) -> None:
        left, right = sorted((root(left), root(right)))
        parent[right] = left

    for field in ("group_id", "template_family", "source_conversation_id"):
        first_seen = {}
        for key, row in sorted(by_id.items()):
            value = row.get(field)
            if value:
                join(first_seen.setdefault(value, key), key)
    for left, right, _score in near_pairs:
        join(left, right)

    components = defaultdict(list)
    for key, row in sorted(by_id.items()):
        components[root(key)].append(row)
    by_label = defaultdict(list)
    for component in components.values():
        labels = {row["intent"] for row in component}
        if len(labels) != 1:
            ids = ", ".join(row["sample_id"] for row in component)
            raise ValueError(f"Related samples have conflicting labels: {ids}")
        by_label[component[0]["intent"]].append(component)

    random = Random(seed)
    splits = {name: [] for name in PROPORTIONS}
    global_target = {name: len(rows) * fraction for name, fraction in PROPORTIONS.items()}
    for label, groups in sorted(by_label.items()):
        if len(groups) < len(PROPORTIONS):
            raise ValueError(f"Need at least three groups for {label}")
        random.shuffle(groups)
        groups.sort(key=len, reverse=True)
        priority = list(PROPORTIONS)
        random.shuffle(priority)
        target = {name: sum(map(len, groups)) * PROPORTIONS[name] for name in priority}
        counts = dict.fromkeys(priority, 0)
        for index, group in enumerate(groups):
            unfilled = [name for name in priority if counts[name] == 0]
            choices = unfilled if len(groups) - index == len(unfilled) else priority
            choice = max(choices, key=lambda name: (
                target[name] - counts[name],
                global_target[name] - len(splits[name]),
            ))
            splits[choice].extend(group)
            counts[choice] += len(group)

    for records in splits.values():
        records.sort(key=lambda row: row["sample_id"])
    return splits


def verify_splits(
    splits: dict[str, list[dict]], near_pairs: list[tuple[str, str, float]],
    labels: set[str],
) -> dict[str, dict[str, int]]:
    """Check class coverage and count overlap between each pair of partitions."""
    keys = ("sample_id", "group_id", "template_family", "source_conversation_id",
            "text_normalized")
    for name in PROPORTIONS:
        if {row["intent"] for row in splits[name]} != labels:
            raise ValueError(f"Missing class coverage in {name}")

    audits = {}
    for left, right in combinations(splits, 2):
        overlap = {}
        for key in keys:
            first = {row.get(key) for row in splits[left]} - {"", None}
            second = {row.get(key) for row in splits[right]} - {"", None}
            overlap[key] = len(first & second)
        first = {row["sample_id"] for row in splits[left]}
        second = {row["sample_id"] for row in splits[right]}
        overlap["near_duplicates"] = sum(
            (a in first and b in second) or (a in second and b in first)
            for a, b, _score in near_pairs
        )
        if any(overlap.values()):
            raise ValueError(f"Dataset leakage between {left} and {right}: {overlap}")
        audits[f"{left}/{right}"] = overlap
    return audits
