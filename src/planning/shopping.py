"""Consolidate plan quantities and track shopping edits within one session."""

import re
from dataclasses import dataclass, field, replace
from decimal import Decimal
from typing import Iterable

from src.recommendation.budget import base_unit, decimal_value
from src.recommendation.ingredient_normalization import UNITS
from src.recommendation.repository import Catalog, Ingredient

ItemKey = tuple[str, str | None]


def _sum(left: Decimal | None, right: Decimal | None) -> Decimal | None:
    return left + right if left is not None and right is not None else None


def aggregate_ingredients(items: Iterable[Ingredient]) -> dict[ItemKey, Ingredient]:
    totals = {}
    for item in items:
        unit, factor = base_unit(item.unit) if item.unit else (None, Decimal(1))
        key = (item.key, unit)
        amount = item.amount * factor if item.amount is not None else None
        if key in totals:
            amount = _sum(totals[key].amount, amount)
        totals[key] = replace(item, amount=amount, unit=unit)
    return totals


def manual_ingredient(name: str, quantity: str, catalog: Catalog) -> Ingredient:
    name = " ".join(name.split())
    key = catalog.ingredient_key(name) if name else ""
    if not key or not any(char.isalpha() for char in key) or len(name) > 80:
        raise ValueError("Enter an ingredient name of up to 80 characters.")
    if key not in catalog.ingredient_keys and key.endswith("s") and key[:-1] in catalog.ingredient_keys:
        key = key[:-1]
    if not quantity.strip():
        return Ingredient(key, name, None, None)
    match = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*([a-zA-Z]+)?\s*", quantity)
    if not match:
        raise ValueError("Enter a quantity such as 250 g or 2 pieces.")
    amount, unit = match.groups()
    if unit:
        unit = catalog.units.get(unit.lower(), unit.lower())
        if unit not in UNITS:
            raise ValueError("Use a supported unit such as g, kg, ml, l, cup or piece.")
    return Ingredient(key, name, decimal_value(amount.replace(",", "."), positive=True), unit)


@dataclass(frozen=True)
class ShoppingRow:
    key: ItemKey
    name: str
    amount: Decimal | None
    checked: bool


@dataclass
class ShoppingList:
    plan: dict[ItemKey, Ingredient] = field(default_factory=dict)
    manual: dict[ItemKey, Ingredient] = field(default_factory=dict)
    checked: set[ItemKey] = field(default_factory=set)
    hidden: set[ItemKey] = field(default_factory=set)

    def sync(self, ingredients: Iterable[Ingredient]) -> None:
        updated = aggregate_ingredients(ingredients)
        before = {key: item.amount for key, item in self.plan.items()}
        after = {key: item.amount for key, item in updated.items()}
        changed = {key for key in before.keys() | after.keys()
                   if key not in before or key not in after or before[key] != after[key]}
        visible_before = before.keys() - self.hidden
        self.checked.difference_update(changed & (visible_before | after.keys()))
        self.hidden.difference_update(changed)
        self.plan = updated

    def add(self, ingredient: Ingredient) -> None:
        self.manual = aggregate_ingredients((*self.manual.values(), ingredient))
        unit = base_unit(ingredient.unit)[0] if ingredient.unit else None
        self.checked.discard((ingredient.key, unit))

    def set_checked(self, key: ItemKey, checked: bool) -> None:
        if checked:
            self.checked.add(key)
        else:
            self.checked.discard(key)

    def remove(self, key: ItemKey) -> None:
        self.manual.pop(key, None)
        self.checked.discard(key)
        if key in self.plan:
            self.hidden.add(key)

    def rows(self) -> tuple[ShoppingRow, ...]:
        visible = (item for key, item in self.plan.items() if key not in self.hidden)
        totals = aggregate_ingredients((*visible, *self.manual.values()))
        return tuple(
            ShoppingRow(key, totals[key].name, totals[key].amount, key in self.checked)
            for key in sorted(totals, key=lambda key: (key[0], key[1] or ""))
        )
