"""Deterministic text cleaning and lexical near-duplicate detection."""

import re
import unicodedata
from collections.abc import Mapping
from html import unescape
from itertools import combinations

NEAR_DUPLICATE_THRESHOLD = 0.84
_HTML_ARTIFACT = re.compile(
    r"<!--.*?-->|</?(?:a|b|br|div|em|i|li|ol|p|span|strong|u|ul)\b[^<>]*>",
    re.IGNORECASE | re.DOTALL,
)


def normalize_text(text: str) -> str:
    """Return model text while preserving ingredients, amounts and negation."""
    if not isinstance(text, str):
        raise ValueError("Text must be a string")
    text = unicodedata.normalize("NFKC", unescape(text))
    text = _HTML_ARTIFACT.sub(" ", text)
    characters = [
        " " if char.isspace() else char
        for char in text
        if char.isspace() or unicodedata.category(char) not in {"Cc", "Cf", "Cs"}
    ]
    normalized = " ".join("".join(characters).casefold().split())
    if not any(char.isalnum() for char in normalized):
        raise ValueError("Text must contain a letter or number")
    return normalized


def near_duplicates(
    texts: Mapping[str, str], threshold: float = NEAR_DUPLICATE_THRESHOLD,
) -> list[tuple[str, str, float]]:
    """Return pairs at or above the character-trigram Sørensen–Dice threshold."""
    if not 0 < threshold <= 1:
        raise ValueError("Threshold must be in (0, 1]")
    fingerprints = {}
    for record_id, text in sorted(texts.items()):
        key = " ".join(re.findall(r"\w+", text.casefold()))
        padded = f"  {key}  "
        fingerprints[record_id] = {padded[i:i + 3] for i in range(len(padded) - 2)}
    matches = []
    for left, right in combinations(fingerprints, 2):
        first, second = fingerprints[left], fingerprints[right]
        size = len(first) + len(second)
        if 2 * min(len(first), len(second)) < threshold * size:
            continue
        score = 2 * len(first & second) / size
        if score >= threshold:
            matches.append((left, right, score))
    return matches
