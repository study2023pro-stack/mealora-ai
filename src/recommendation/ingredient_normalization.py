"""Normalize ingredient names using explicit culinary aliases."""

from src.ai.preprocessing import normalize_text

UNITS = frozenset({"g", "kg", "ml", "l", "tsp", "tbsp", "cup", "piece", "clove", "pinch"})


def normalize_ingredient(ingredient: dict, aliases: dict) -> dict:
    """Keep original wording and unknown quantities alongside canonical keys."""
    name = normalize_text(ingredient["name"])
    original = ingredient["original_text"]
    normalize_text(original)
    if ingredient["unit"] is None:
        unit = None
    else:
        key = normalize_text(ingredient["unit"])
        unit = aliases["units"].get(key, key)
        if unit not in UNITS:
            raise ValueError(f"Unsupported ingredient unit: {unit}")
    return {
        "name": ingredient["name"],
        "normalized_name": aliases["ingredients"].get(name, name),
        "quantity": ingredient["quantity"],
        "unit": unit,
        "original_text": original,
    }
