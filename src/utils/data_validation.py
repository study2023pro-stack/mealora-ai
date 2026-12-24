"""Validate the Phase 04 source schemas and preserve unknown values."""

import math
import re
from collections import Counter
from datetime import date

from src.ai.preprocessing import normalize_text
from src.recommendation.ingredient_normalization import UNITS, normalize_ingredient

INTENT_FIELDS = (
    "sample_id", "text", "intent", "source_id", "origin_type", "group_id",
    "language", "template_family", "ambiguity_flag", "notes",
)
PRICE_FIELDS = (
    "ingredient_id", "ingredient_name", "price_mad", "price_quantity",
    "price_unit", "source_id", "location", "observed_date", "price_type",
    "confidence", "notes",
)
NUTRIENTS = {"calories_kcal", "protein_g", "carbohydrates_g", "fat_g", "fiber_g"}
CHALLENGE_ACTIONS = {"classify", "clarify", "unsupported", "out_of_domain"}
LABELS = (
    "greeting", "recommend_recipe", "ingredient_based_recipe", "budget_meal_plan",
    "dietary_preference", "ingredient_exclusion", "weekly_meal_plan", "nutrition_query",
    "shopping_list", "meal_plan_adjustment", "help", "goodbye",
)


def _identifier(value: object) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value))


def prepare_intents(
    rows: list[dict], labels: set[str], source_id: str, *, challenge: bool = False,
) -> tuple[list[dict], dict[str, int]]:
    """Clean valid rows, count rejections and fail on contradictions."""
    rows = sorted(rows, key=lambda row: row["sample_id"])
    ids = [row["sample_id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate sample ID")
    valid = []
    rejected: Counter[str] = Counter()
    seen_text = {}
    for row in rows:
        if (
            row["source_id"] != source_id or row["origin_type"] != "synthetic"
            or row["language"] != "en" or not _identifier(row["sample_id"])
            or not _identifier(row["group_id"])
            or (row["template_family"] and not _identifier(row["template_family"]))
            or row["ambiguity_flag"] not in {"true", "false"}
        ):
            rejected["invalid_metadata"] += 1
            continue
        action = row.get("expected_action", "classify") if challenge else "classify"
        if action not in CHALLENGE_ACTIONS or (action != "classify" and row["intent"]):
            rejected["invalid_challenge_action"] += 1
            continue
        if action == "classify" and row["intent"] not in labels:
            rejected["unknown_intent"] += 1
            continue
        ambiguous = row["ambiguity_flag"] == "true"
        if ambiguous and not challenge:
            rejected["unresolved_ambiguity"] += 1
            continue
        if challenge and (ambiguous != (action == "clarify") or not row["notes"].strip()):
            rejected["invalid_challenge_annotation"] += 1
            continue
        try:
            normalized = normalize_text(row["text"])
        except ValueError:
            rejected["empty_text"] += 1
            continue
        if normalized in seen_text:
            prior = seen_text[normalized]
            prior_label = prior["intent"], prior.get("expected_action")
            this_label = row["intent"], row.get("expected_action")
            if prior_label != this_label:
                raise ValueError(f"Conflicting labels for {prior['sample_id']} and {row['sample_id']}")
            prior_family = prior["group_id"], prior["template_family"]
            this_family = row["group_id"], row["template_family"]
            if prior_family != this_family:
                raise ValueError("Duplicate text spans unrelated groups. Reconcile source groups first.")
            reason = "exact_duplicate" if prior["text"] == row["text"] else "normalized_duplicate"
            rejected[reason] += 1
            continue
        seen_text[normalized] = row
        valid.append(dict(row, text_normalized=normalized))
    return valid, dict(rejected)


def _number(value: object, minimum: float, *, allow_minimum: bool = False) -> bool:
    if type(value) not in (int, float) or not math.isfinite(value):
        return False
    return value >= minimum if allow_minimum else value > minimum


def validate_price(row: dict, source_ids: set[str]) -> None:
    """Validate per-unit MAD references, including explicitly unpriced rows."""
    if not _identifier(row["ingredient_id"]) or not normalize_text(row["ingredient_name"]):
        raise ValueError("Invalid price ingredient")
    if row["price_type"] == "unknown":
        fields = ("price_mad", "price_quantity", "price_unit", "source_id",
                  "location", "observed_date", "confidence")
        if any(row[field] for field in fields):
            raise ValueError("Unknown price must leave measurement fields empty")
        return
    if row["price_type"] not in {"observed", "illustrative"}:
        raise ValueError("Invalid price type")
    if not _number(float(row["price_mad"]), 0) or not _number(float(row["price_quantity"]), 0):
        raise ValueError("Price and reference quantity must be positive")
    if row["source_id"] not in source_ids or row["price_unit"] not in UNITS:
        raise ValueError("Price source or unit is invalid")
    if row["confidence"] not in {"low", "medium", "high"} or not row["notes"].strip():
        raise ValueError("Known prices require confidence and a note")
    if row["observed_date"]:
        date.fromisoformat(row["observed_date"])
    if row["price_type"] == "observed" and not (row["location"] and row["observed_date"]):
        raise ValueError("Observed prices require a location and date")


def validate_nutrition(
    nutrition: dict | None, basis: str | None, source_id: str | None,
    approved_sources: set[str],
) -> None:
    """Require evidence and a single measurement basis for known nutrients."""
    if nutrition is None:
        if basis is not None or source_id is not None:
            raise ValueError("Missing nutrition requires null basis and source")
        return
    if not isinstance(nutrition, dict) or not nutrition.keys() <= NUTRIENTS:
        raise ValueError("Unexpected nutrient fields")
    known = [amount for amount in nutrition.values() if amount is not None]
    if not known or any(not _number(amount, 0, allow_minimum=True) for amount in known):
        raise ValueError("Nutrients require a nonempty set of nonnegative measurements")
    if basis not in {"per_serving", "per_100_g", "whole_recipe"} or source_id not in approved_sources:
        raise ValueError("Known nutrition requires an approved source and a single basis")


def prepare_recipe(recipe: dict, aliases: dict, rules: dict, source_id: str) -> dict:
    """Return the canonical recipe and derive limited ingredient-based metadata."""
    if (
        recipe["source_id"] != source_id or not _identifier(recipe["recipe_id"])
        or not _identifier(recipe["source_recipe_id"])
    ):
        raise ValueError("Invalid recipe identity or provenance")
    normalize_text(recipe["title"])
    if not isinstance(recipe["ingredients"], list) or not recipe["ingredients"]:
        raise ValueError("Recipe needs a nonempty ingredient list")
    ingredients = []
    for item in recipe["ingredients"]:
        if not isinstance(item, dict):
            raise ValueError("Ingredient must be an object")
        if item["quantity"] is not None and not _number(item["quantity"], 0):
            raise ValueError("Ingredient quantity must be a positive number or null")
        ingredients.append(normalize_ingredient(item, aliases))
    names = {item["normalized_name"] for item in ingredients}
    known = [rules[name] for name in sorted(names & rules.keys())]
    all_listed = len(known) == len(names)
    allergens = {flag for rule in known for flag in rule["allergens"]}
    categories = {rule["category"] for rule in known}
    tags = []
    if all_listed:
        if categories <= {"plant", "dairy", "egg"}:
            tags.append("vegetarian")
        if categories == {"plant"}:
            tags.append("vegan")
        if not allergens & {"wheat", "gluten", "gluten_possible"}:
            tags.append("gluten_free")
        if "dairy" not in categories and "milk" not in allergens:
            tags.append("dairy_free")

    meal_type = recipe.get("meal_type")
    if meal_type not in {None, "breakfast", "lunch", "dinner"}:
        raise ValueError("Invalid meal type")
    for key, minimum in (("servings", 1), ("prep_time_minutes", 0), ("cook_time_minutes", 0)):
        value = recipe.get(key)
        if value is not None and (type(value) is not int or value < minimum):
            raise ValueError(f"Invalid {key}")
    prep, cook = recipe.get("prep_time_minutes"), recipe.get("cook_time_minutes")
    instructions = recipe.get("instructions")
    if instructions is not None:
        if not isinstance(instructions, list) or not instructions:
            raise ValueError("Instructions must be a nonempty list or null")
        for step in instructions:
            normalize_text(step)
    validate_nutrition(
        recipe.get("nutrition"), recipe.get("nutrition_basis"),
        recipe.get("nutrition_source_id"), set(),
    )
    if recipe.get("estimated_cost_mad") is not None or recipe.get("cost_source_id") is not None:
        raise ValueError("This source revision carries no recipe pricing")

    return {
        "recipe_id": recipe["recipe_id"],
        "title": recipe["title"],
        "source_id": source_id,
        "source_recipe_id": recipe["source_recipe_id"],
        "ingredients": ingredients,
        "meal_type": meal_type,
        "cuisine": recipe.get("cuisine"),
        "servings": recipe.get("servings"),
        "prep_time_minutes": prep,
        "cook_time_minutes": cook,
        "total_time_minutes": None if prep is None or cook is None else prep + cook,
        "instructions": instructions,
        "dietary_tags": tags,
        "dietary_tags_status": "rule_derived" if all_listed else "unknown",
        "allergen_flags": sorted(allergens),
        "allergen_status": "ingredient_screened" if all_listed else "unknown",
        "nutrition": None,
        "nutrition_basis": None,
        "nutrition_source_id": None,
        "estimated_cost_mad": None,
        "cost_status": "unknown",
        "cost_source_id": None,
        "data_quality_flags": [] if all_listed else ["unmapped_ingredient"],
    }
