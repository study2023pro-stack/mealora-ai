"""Read immutable recipe records and ingredient aliases from the catalog."""

import json
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from src.ai.artifacts import ROOT, read_json
from src.ai.preprocessing import normalize_text

MEALS = ("breakfast", "lunch", "dinner")
DIETS = frozenset({"vegetarian", "vegan", "dairy_free", "gluten_free"})


@dataclass(frozen=True)
class Ingredient:
    key: str
    name: str
    amount: Decimal | None
    unit: str | None


@dataclass(frozen=True)
class Recipe:
    id: str
    title: str
    meal: str
    servings: int
    ingredients: tuple[Ingredient, ...]
    instructions: tuple[str, ...]
    diets: frozenset[str]
    allergens: frozenset[str]
    screened: bool
    minutes: int | None
    cuisine: str | None
    source: str
    nutrition: Mapping | None
    nutrition_basis: str | None
    nutrition_source: str | None

    def scale(self, servings: int) -> tuple[Ingredient, ...]:
        if type(servings) is not int or not 1 <= servings <= 100:
            raise ValueError("Servings must be a whole number from 1 to 100.")
        return tuple(
            replace(item, amount=item.amount * servings / self.servings)
            if item.amount is not None else item for item in self.ingredients
        )


@dataclass(frozen=True)
class Catalog:
    recipes: tuple[Recipe, ...]
    aliases: Mapping[str, str]
    units: Mapping[str, str]
    ingredient_keys: frozenset[str]

    def ingredient_key(self, name: str) -> str:
        text = normalize_text(name).strip(".,!?")
        return self.aliases.get(text, text)


@lru_cache(maxsize=4)
def load_catalog(root: Path = ROOT) -> Catalog:
    aliases = read_json(root / "data/reference/ingredient_aliases.json")
    rule_keys = read_json(root / "data/reference/dietary_rules.json")["ingredients"]
    path = root / "data/processed/recipes/recipes_clean.jsonl"
    recipes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line, parse_float=Decimal)
        ingredients = tuple(
            Ingredient(item["normalized_name"], item["name"],
                       Decimal(item["quantity"]) if item["quantity"] is not None else None,
                       item["unit"])
            for item in row["ingredients"]
        )
        nutrition = row["nutrition"]
        recipes.append(Recipe(
            row["recipe_id"], row["title"], row["meal_type"], row["servings"], ingredients,
            tuple(row["instructions"]), frozenset(row["dietary_tags"]),
            frozenset(row["allergen_flags"]),
            row["allergen_status"] == "ingredient_screened"
            and all(item.key in rule_keys for item in ingredients),
            row["total_time_minutes"], row["cuisine"], row["source_url"],
            MappingProxyType(nutrition) if nutrition else None,
            row["nutrition_basis"], row["nutrition_source_id"],
        ))
    if not recipes or len(recipes) != len({recipe.id for recipe in recipes}):
        raise ValueError("Recipe catalog is empty or contains duplicate identifiers.")
    return Catalog(
        tuple(recipes), MappingProxyType(aliases["ingredients"]),
        MappingProxyType(aliases["units"]),
        frozenset(item.key for recipe in recipes for item in recipe.ingredients),
    )
