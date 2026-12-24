from src.recommendation.ingredient_normalization import normalize_ingredient


def test_ingredient_normalization_uses_declared_aliases():
    result = normalize_ingredient(
        {"name": "  Tomatoes ", "quantity": 250, "unit": "Grams",
         "original_text": "250 grams of tomatoes"},
        {"ingredients": {"tomatoes": "tomato"}, "units": {"grams": "g"}},
    )
    assert result["normalized_name"] == "tomato"
    assert result["unit"] == "g"
    assert result["original_text"] == "250 grams of tomatoes"


def test_unknown_quantities_and_distinct_names_are_preserved():
    aliases = {"ingredients": {}, "units": {}}
    for name in ("almond milk", "milk", "wheat flour", "gluten-free flour"):
        normalized = normalize_ingredient(
            {"name": name, "quantity": None, "unit": None, "original_text": name},
            aliases,
        )
        assert normalized["normalized_name"] == name
        assert normalized["quantity"] is None and normalized["unit"] is None
