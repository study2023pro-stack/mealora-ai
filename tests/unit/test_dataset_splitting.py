import pytest

from src.ai.dataset_splitting import split_intents, verify_splits


def examples():
    return [
        dict(sample_id=f"{label}{i}-{j}", group_id=f"{label}{i}",
             template_family=f"{label}{i}", intent=label,
             text_normalized=f"message {label} {i} {j}")
        for label in ("a", "b") for i in range(10) for j in range(3)
    ]


def test_split_is_deterministic_stratified_and_keeps_related_samples_together():
    rows = examples()
    near = [(rows[0]["sample_id"], rows[3]["sample_id"], 0.9)]
    splits = split_intents(rows, near, seed=42)
    assert splits == split_intents(list(reversed(rows)), near, seed=42)
    assert len(splits["train"]) == 42
    assert all({row["intent"] for row in split} == {"a", "b"}
               for split in splits.values())
    assert all(set(overlaps.values()) == {0}
               for overlaps in verify_splits(splits, near, {"a", "b"}).values())


def test_cross_split_leakage_fails_validation():
    splits = split_intents(examples(), [], seed=42)
    crossing = [(splits["train"][0]["sample_id"], splits["test"][0]["sample_id"], 1.0)]
    with pytest.raises(ValueError, match="leakage"):
        verify_splits(splits, crossing, {"a", "b"})


def test_insufficient_independent_groups_fails_instead_of_random_splitting():
    rows = [row for row in examples() if row["group_id"] in {"a0", "a1"}]
    with pytest.raises(ValueError, match="three groups"):
        split_intents(rows, [], seed=42)
