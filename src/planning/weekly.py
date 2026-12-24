"""Plan 21 meal slots without relaxing ingredient or budget constraints."""

from collections import Counter
from dataclasses import dataclass, replace
from decimal import Decimal

from src.planning.shopping import aggregate_ingredients
from src.recommendation.budget import Cost, Price, estimate_cost
from src.recommendation.engine import Preferences, Recommendation, constraints_text, rank
from src.recommendation.repository import MEALS, Catalog, Ingredient

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


@dataclass(frozen=True)
class Slot:
    day: str
    meal: str
    option: Recommendation | None
    issue: str | None = None


@dataclass(frozen=True)
class Week:
    slots: tuple[Slot, ...]
    preferences: Preferences
    cost: Cost
    shopping_list: tuple[Ingredient, ...]
    unpriced: tuple[str, ...]
    reason: str | None

    @property
    def complete(self) -> bool:
        return all(slot.option is not None for slot in self.slots)

    @property
    def budget_verified(self) -> bool:
        return self.complete and self.preferences.budget is not None and self.cost.status == "known"


def _meal_options(
    catalog: Catalog, prefs: Preferences, prices: tuple[Price, ...], meal: str,
) -> tuple[tuple[Recommendation, ...], tuple[str, ...], str | None]:
    options = rank(catalog, replace(prefs, meal=meal), prices)
    if not options:
        return (), (), "No compatible catalog recipe for this meal." + constraints_text(
            replace(prefs, meal=None),
        )
    if prefs.budget is None:
        return options, (), None
    unpriced = tuple(sorted({name for item in options for name in item.cost.missing}))
    verified = tuple(item for item in options if item.cost.status == "known")
    if prefs.budget.period == "meal":
        verified = tuple(item for item in verified if item.cost.subtotal <= prefs.budget.mad)
    issue = None if verified else (
        "Ingredient prices are incomplete." if unpriced else "Recipes exceed the meal budget."
    )
    return verified, unpriced, issue


def plan_ingredients(slots: tuple[Slot, ...]) -> tuple[Ingredient, ...]:
    totals = aggregate_ingredients(
        item for slot in slots if slot.option for item in slot.option.ingredients
    )
    return tuple(totals[key] for key in sorted(totals, key=lambda key: (key[0], key[1] or "")))


def _summarize(slots: tuple[Slot, ...], prefs: Preferences, prices: tuple[Price, ...],
               unpriced: tuple[str, ...]) -> Week:
    ingredients = plan_ingredients(slots)
    estimates = tuple(estimate_cost(slot.option.ingredients, prices)
                      for slot in slots if slot.option)
    lines = tuple(line for estimate in estimates for line in estimate.lines)
    cost_missing = tuple(sorted({key for estimate in estimates for key in estimate.missing}))
    cost = (Cost("partial" if cost_missing else "known",
                 sum((line.subtotal for line in lines), Decimal(0)), cost_missing, lines)
            if lines else Cost("unknown", None, cost_missing))
    issues = tuple(dict.fromkeys(slot.issue for slot in slots if slot.issue))
    shopping = tuple(item for item in ingredients if item.key not in prefs.pantry)
    missing = tuple(sorted(set(cost.missing) | set(unpriced)))
    return Week(slots, prefs, cost, shopping, missing, " ".join(issues) if issues else None)


def build_week(catalog: Catalog, prefs: Preferences, prices: tuple[Price, ...] = ()) -> Week:
    choices = {meal: _meal_options(catalog, prefs, prices, meal) for meal in MEALS}
    schedule = [(day, meal) for day in DAYS for meal in MEALS]
    weekly = prefs.budget is not None and prefs.budget.period == "week"
    minimum = {
        meal: min((item.cost.subtotal for item in options), default=Decimal(0))
        for meal, (options, _, _) in choices.items()
    } if weekly else {}
    reserve = sum((minimum[meal] for _, meal in schedule), Decimal(0)) if weekly else Decimal(0)
    remaining = prefs.budget.mad if weekly else Decimal(0)
    seen = Counter()
    slots = []
    for day, meal in schedule:
        options, _, issue = choices[meal]
        if weekly:
            reserve -= minimum[meal]
            affordable = tuple(item for item in options if item.cost.subtotal <= remaining)
            # Preserve the cheapest known completion when it is still feasible.
            reserved = tuple(item for item in affordable if item.cost.subtotal + reserve <= remaining)
            options = reserved or affordable
        if not options:
            slots.append(Slot(day, meal, None, issue or "Insufficient remaining weekly budget."))
            continue
        option = min(options, key=lambda item: (
            seen[item.recipe.id] if not weekly or reserved else item.cost.subtotal,
            -item.score, item.recipe.id,
        ))
        seen[option.recipe.id] += 1
        if weekly:
            remaining -= option.cost.subtotal
        slots.append(Slot(day, meal, option))
    unpriced = tuple({key for meal in MEALS for key in choices[meal][1]
                      if any(slot.meal == meal and slot.option is None for slot in slots)})
    return _summarize(tuple(slots), prefs, prices, unpriced)


def replace_meal(
    catalog: Catalog, plan: Week, index: int, prices: tuple[Price, ...] = (),
    *, target: str | None = None,
) -> Week | None:
    if not 0 <= index < len(plan.slots):
        raise ValueError("Choose a valid meal slot.")
    slot = plan.slots[index]
    options, _, _ = _meal_options(catalog, plan.preferences, prices, slot.meal)
    seen = Counter(s.option.recipe.id for s in plan.slots if s.option)
    budget = plan.preferences.budget
    for option in sorted(options, key=lambda item: (seen[item.recipe.id], -item.score, item.recipe.id)):
        if slot.option and option.recipe.id == slot.option.recipe.id:
            continue
        if target and target not in {option.recipe.id, option.recipe.title.casefold(), *option.recipe.diets,
                                     *(item.key for item in option.ingredients)}:
            continue
        slots = plan.slots[:index] + (replace(slot, option=option, issue=None),) + plan.slots[index + 1:]
        revised = _summarize(slots, plan.preferences, prices, ())
        if budget and budget.period == "week" and (
            revised.cost.status != "known" or revised.cost.subtotal > budget.mad
        ):
            continue
        if budget and budget.period == "meal" and any(
            (cost := estimate_cost(s.option.ingredients, prices)).status != "known"
            or cost.subtotal > budget.mad for s in slots if s.option
        ):
            continue
        return revised
    return None
