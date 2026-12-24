import pytest

from src.utils.data_validation import (
    prepare_intents, prepare_recipe, validate_nutrition, validate_price,
)


def intent_row(sample_id, text, intent="greeting"):
    return dict(
        sample_id=sample_id, text=text, intent=intent, source_id="local",
        origin_type="synthetic", group_id="hello", language="en",
        template_family="hello", ambiguity_flag="false", notes="",
    )


@pytest.mark.parametrize(
    ("repeated", "reason"), [("Hi!", "exact_duplicate"), (" HI! ", "normalized_duplicate")],
)
def test_duplicates_are_removed_without_overwriting_original_text(repeated, reason):
    rows = [intent_row("a", "Hi!"), intent_row("b", repeated)]
    valid, rejected = prepare_intents(rows, {"greeting"}, "local")
    assert valid[0]["text"] == "Hi!" and valid[0]["text_normalized"] == "hi!"
    assert rejected == {reason: 1}


def test_duplicate_ids_and_conflicting_labels_fail():
    with pytest.raises(ValueError, match="Duplicate sample ID"):
        prepare_intents([intent_row("a", "Hi"), intent_row("a", "Hey")],
                        {"greeting"}, "local")
    with pytest.raises(ValueError, match="Conflicting labels"):
        prepare_intents([intent_row("a", "Hi"), intent_row("b", "HI", "help")],
                        {"greeting", "help"}, "local")


def test_invalid_labels_and_unresolved_ambiguity_are_quarantined():
    uncertain = intent_row("b", "Maybe later?")
    uncertain["ambiguity_flag"] = "true"
    valid, rejected = prepare_intents(
        [intent_row("a", "Hi", "other"), uncertain], {"greeting"}, "local",
    )
    assert not valid
    assert rejected == {"unknown_intent": 1, "unresolved_ambiguity": 1}


def test_unknown_ingredient_prevents_positive_dietary_inference():
    recipe = dict(
        recipe_id="r1", source_id="recipes", source_recipe_id="s1", title="Soup",
        ingredients=[dict(name="Mystery sauce", quantity=None, unit=None,
                          original_text="Mystery sauce, to taste")],
    )
    result = prepare_recipe(recipe, {"ingredients": {}, "units": {}}, {}, "recipes")
    assert result["dietary_tags"] == []
    assert result["dietary_tags_status"] == result["allergen_status"] == "unknown"
    assert result["nutrition"] is result["estimated_cost_mad"] is None
    assert result["ingredients"][0]["quantity"] is None


def test_invalid_recipe_quantity_is_rejected():
    recipe = dict(
        recipe_id="r1", source_id="recipes", source_recipe_id="s1", title="Soup",
        ingredients=[dict(name="Salt", quantity=-1, unit="g", original_text="salt")],
    )
    with pytest.raises(ValueError, match="quantity"):
        prepare_recipe(recipe, {"ingredients": {}, "units": {}}, {}, "recipes")


def test_unknown_prices_cannot_encode_zero():
    price = dict(
        ingredient_id="rice", ingredient_name="rice", price_type="unknown",
        price_mad="", price_quantity="", price_unit="", source_id="", location="",
        observed_date="", confidence="", notes="No verified benchmark",
    )
    validate_price(price, set())
    with pytest.raises(ValueError, match="Unknown price"):
        validate_price(dict(price, price_mad="0"), set())


def test_nutrition_requires_evidence_and_explicit_basis():
    values = {"calories_kcal": 120, "protein_g": None}
    validate_nutrition(values, "per_serving", "reference", {"reference"})
    with pytest.raises(ValueError, match="approved source"):
        validate_nutrition(values, "per_serving", "reference", set())
    with pytest.raises(ValueError, match="null basis"):
        validate_nutrition(None, "per_serving", None, set())
