"""Apply hard recipe constraints before deterministic preference ranking."""

import re
from dataclasses import dataclass
from decimal import Decimal

from src.recommendation.budget import Budget, Cost, Price, estimate_cost
from src.recommendation.repository import DIETS, MEALS, Catalog, Ingredient, Recipe

ALLERGEN_NOTE = (
    "Ingredient screening uses the declared recipe data. Check ingredient labels and "
    "preparation for cross-contact. The catalog cannot guarantee allergen safety."
)


@dataclass(frozen=True)
class Preferences:
    meal: str | None = None
    servings: int = 2
    diets: frozenset[str] = frozenset()
    pantry: frozenset[str] = frozenset()
    pantry_only: bool = False
    exclusions: frozenset[str] = frozenset()
    allergies: frozenset[str] = frozenset()
    budget: Budget | None = None
    fast: bool = False
    max_minutes: int | None = None
    favorite_cuisine: str | None = None
    liked: frozenset[str] = frozenset()

    def __post_init__(self):
        if self.meal is not None and self.meal not in MEALS:
            raise ValueError("Choose breakfast, lunch or dinner.")
        if type(self.servings) is not int or not 1 <= self.servings <= 100:
            raise ValueError("Servings must be a whole number from 1 to 100.")
        if not self.diets <= DIETS:
            raise ValueError("The catalog cannot verify that dietary pattern.")
        if self.max_minutes is not None and (
            type(self.max_minutes) is not int or self.max_minutes <= 0
        ):
            raise ValueError("Use a positive whole number of cooking minutes.")


@dataclass(frozen=True)
class Recommendation:
    recipe: Recipe
    servings: int
    ingredients: tuple[Ingredient, ...]
    matched: tuple[str, ...]
    missing: tuple[Ingredient, ...]
    cost: Cost
    score: Decimal
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class Results:
    options: tuple[Recommendation, ...]
    unverified: tuple[Recommendation, ...] = ()
    reason: str | None = None


def constraints_text(prefs: Preferences) -> str:
    limits = []
    if prefs.meal:
        limits.append(prefs.meal)
    if prefs.diets:
        limits.append(", ".join(sorted(diet.replace("_", "-") for diet in prefs.diets)))
    if prefs.exclusions:
        limits.append("exclude " + ", ".join(sorted(prefs.exclusions)))
    if prefs.allergies:
        limits.append("screen " + ", ".join(sorted(prefs.allergies)))
    if prefs.pantry_only:
        limits.append("pantry ingredients only")
    if prefs.max_minutes:
        limits.append(f"up to {prefs.max_minutes} minutes")
    return f" Requested constraints include {', '.join(limits)}." if limits else ""


def _mentions(ingredient: str, terms: frozenset[str]) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", ingredient) for term in terms)


def compatible(recipe: Recipe, prefs: Preferences) -> bool:
    if prefs.meal is not None and recipe.meal != prefs.meal:
        return False
    if not prefs.diets <= recipe.diets:
        return False
    if prefs.max_minutes is not None and (
        recipe.minutes is None or recipe.minutes > prefs.max_minutes
    ):
        return False
    if prefs.allergies and not recipe.screened:
        return False
    if (prefs.allergies | prefs.exclusions) & recipe.allergens:
        return False
    keys = {item.key for item in recipe.ingredients}
    if any(_mentions(key, prefs.exclusions | prefs.allergies) for key in keys):
        return False
    return not prefs.pantry_only or keys <= prefs.pantry


def rank(catalog: Catalog, prefs: Preferences, prices: tuple[Price, ...]) -> tuple[Recommendation, ...]:
    records = []
    for recipe in catalog.recipes:
        if not compatible(recipe, prefs):
            continue
        ingredients = recipe.scale(prefs.servings)
        matched = tuple(dict.fromkeys(item.key for item in ingredients if item.key in prefs.pantry))
        missing = tuple(item for item in ingredients if item.key not in prefs.pantry)
        cost = estimate_cost(ingredients, prices)
        score = Decimal(4 * len(matched)) / len(ingredients) - Decimal("0.15") * len(missing)
        reasons = []
        if prefs.diets:
            reasons.append("Matches the catalog's ingredient-derived dietary tags.")
        if prefs.exclusions or prefs.allergies:
            reasons.append("Passes the requested declared-ingredient filters.")
        if matched:
            reasons.append(f"Uses {', '.join(matched)} from your pantry list.")
        if prefs.fast and recipe.minutes is not None and recipe.minutes <= 30:
            score += Decimal("0.75")
            reasons.append(f"Catalog preparation and cooking time is {recipe.minutes} minutes.")
        if prefs.favorite_cuisine and recipe.cuisine and prefs.favorite_cuisine in recipe.cuisine.casefold():
            score += Decimal("0.75")
            reasons.append(f"Matches the {recipe.cuisine} cuisine preference.")
        liked = prefs.liked & {item.key for item in ingredients}
        if liked:
            score += Decimal("0.5") * len(liked)
            reasons.append(f"Contains preferred ingredients: {', '.join(sorted(liked))}.")
        if not reasons:
            reasons.append(f"Matches the requested {recipe.meal} category."
                           if prefs.meal else "Available in the recipe catalog.")
        records.append(Recommendation(recipe, prefs.servings, ingredients, matched, missing,
                                      cost, score, tuple(reasons)))
    return tuple(sorted(records, key=lambda item: (-item.score, item.recipe.id)))


def recommend(
    catalog: Catalog, prefs: Preferences, prices: tuple[Price, ...] = (), *, limit: int = 3,
) -> Results:
    ranked = rank(catalog, prefs, prices)
    if not ranked:
        return Results((), reason="No catalog recipe meets the requested constraints."
                       + constraints_text(prefs))
    if prefs.budget is None:
        return Results(ranked[:limit])
    if prefs.budget.period == "week":
        return Results((), reason="Use a seven-day plan to check a weekly budget.")
    verified = tuple(
        item for item in ranked
        if item.cost.status == "known" and item.cost.subtotal <= prefs.budget.mad
    )
    if verified:
        return Results(tuple(sorted(verified, key=lambda item: (-item.score, item.cost.subtotal,
                                                               item.recipe.id)))[:limit])
    unknown = tuple(
        item for item in ranked if item.cost.status != "known"
        and (item.cost.subtotal is None or item.cost.subtotal <= prefs.budget.mad)
    )
    reason = ("More ingredient prices are needed to verify this budget." if unknown
              else "No compatible recipe fits the meal budget with the provided prices.")
    return Results((), unknown[:limit], reason)
