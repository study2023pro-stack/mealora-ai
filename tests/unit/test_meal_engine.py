from decimal import Decimal

import pytest

from src.planning.weekly import build_week, replace_meal
from src.recommendation.budget import Budget, Price, estimate_cost
from src.recommendation.engine import Preferences, recommend
from src.recommendation.repository import load_catalog


def test_catalog_and_vegetarian_rank_with_pantry_and_exclusion():
    catalog = load_catalog()
    assert len(catalog.recipes) == 30
    result = recommend(catalog, Preferences(
        meal="dinner", diets=frozenset({"vegetarian"}),
        pantry=frozenset({"red lentil", "carrot"}), exclusions=frozenset({"tomato"}),
    ))
    first = result.options[0]
    assert first.recipe.title == "Red lentil and carrot pot"
    assert {"red lentil", "carrot"} <= set(first.matched)
    assert all(option.recipe.meal == "dinner" for option in result.options)
    assert all("tomato" not in {i.key for i in option.ingredients} for option in result.options)


def test_cost_scales_servings_and_reconciles_metric_units():
    recipe = load_catalog().recipes[0]
    items = recipe.scale(4)
    assert items[0].amount == Decimal("180")
    partial = estimate_cost(items, (Price("rolled oats", 20, 1, "kg"),))
    assert (partial.status, partial.subtotal) == ("partial", Decimal("3.60"))
    assert "milk" in partial.missing
    prices = (
        Price("rolled oats", 20, 1, "kg"), Price("milk", 12, 1, "l"),
        Price("orange", 2, 1, "piece"), Price("date", 1, 1, "piece"),
    )
    known = estimate_cost(items, prices)
    assert (known.status, known.subtotal) == ("known", Decimal("22.80"))
    assert estimate_cost(items, ()).subtotal is None
    assert estimate_cost(items, (Price("milk", 3, 1, "cup"),)).status == "unknown"


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True])
def test_invalid_prices_and_budgets(value):
    with pytest.raises(ValueError):
        Price("oats", value, 1, "kg")
    with pytest.raises(ValueError):
        Budget(value, "meal")


def test_week_variety_no_silent_infeasibility_and_replacement():
    catalog = load_catalog()
    prefs = Preferences(diets=frozenset({"vegetarian"}), servings=3)
    plan = build_week(catalog, prefs)
    assert len(plan.slots) == 21 and plan.complete
    assert len({s.option.recipe.id for s in plan.slots if s.option}) >= 14
    changed = replace_meal(catalog, plan, 0)
    assert changed.slots[0].option.recipe.id != plan.slots[0].option.recipe.id
    assert changed.slots[1:] == plan.slots[1:]
    blocked = build_week(catalog, Preferences(pantry_only=True, pantry=frozenset({"carrot"})))
    assert not blocked.complete and all(slot.option is None for slot in blocked.slots)


def test_week_cost_is_aggregate_and_budget_stays_hard():
    catalog = load_catalog()
    prices = tuple(Price(key, 1, 1, unit)
                   for key, unit in sorted({(i.key, i.unit)
                   for recipe in catalog.recipes for i in recipe.ingredients}))
    plan = build_week(catalog, Preferences(budget=Budget(9999, "week")), prices)
    assert plan.complete and plan.cost.status == "known" and plan.cost.subtotal <= 9999
    assert len(plan.shopping_list) > 10
    limited = build_week(catalog, Preferences(budget=Budget(1, "week")), prices)
    assert not limited.complete and limited.reason
    no_prices = build_week(catalog, Preferences(budget=Budget(9999, "week")))
    assert not no_prices.complete and no_prices.unpriced
