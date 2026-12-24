"""Cover data behavior independently of the Streamlit widgets."""

import csv
from decimal import Decimal
from io import StringIO

import pytest

from src.planning.shopping import ShoppingList, manual_ingredient
from src.planning.weekly import build_week, plan_ingredients
from src.recommendation.budget import Price
from src.recommendation.engine import Preferences
from src.recommendation.repository import Ingredient, load_catalog
from src.ui.backend import export_plan, export_shopping, search_recipes
from src.ui.state import Workspace


def item(name: str, amount: str | None, unit: str | None) -> Ingredient:
    return Ingredient(name, name, Decimal(amount) if amount else None, unit)


def test_shopping_units_pantry_and_unknown_quantities() -> None:
    plan = build_week(load_catalog(), Preferences(pantry=frozenset({"carrot"})))
    assert any(i.key == "carrot" for i in plan_ingredients(plan.slots))
    assert not any(i.key == "carrot" for i in plan.shopping_list)
    shopping = ShoppingList()
    shopping.sync((item("carrot", "250", "g"), item("carrot", "1", "kg"),
                   item("carrot", "2", "piece"), item("salt", None, "g")))
    rows = {row.key: row for row in shopping.rows()}
    assert rows["carrot", "g"].amount == 1250
    assert rows["carrot", "piece"].amount == 2
    assert rows["salt", "g"].amount is None


def test_manual_merge_and_plan_sync_reset_changed_checks_only() -> None:
    shopping = ShoppingList()
    carrot, salt = ("carrot", "g"), ("salt", "g")
    shopping.sync((item("carrot", "250", "g"), item("salt", "20", "g")))
    shopping.add(item("carrot", "0.5", "kg"))
    shopping.set_checked(carrot, True)
    shopping.set_checked(salt, True)
    shopping.sync((item("carrot", "350", "g"), Ingredient("salt", "Sea salt", Decimal(20), "g")))
    rows = {row.key: row for row in shopping.rows()}
    assert rows[carrot].amount == 850 and not rows[carrot].checked
    assert rows[salt].checked
    shopping.remove(salt)
    shopping.sync((item("salt", "20", "g"),))
    assert [(row.key, row.amount) for row in shopping.rows()] == [(carrot, Decimal(500))]
    shopping.sync((item("salt", "30", "g"),))
    assert any(row.key == salt for row in shopping.rows())
    shopping.remove(carrot)
    assert all(row.key != carrot for row in shopping.rows())


def test_manual_quantities_validate_and_keep_unknown_amounts() -> None:
    catalog = load_catalog()
    parsed = manual_ingredient(" Carrots ", "1.5 kilograms", catalog)
    assert parsed.amount == Decimal("1.5") and parsed.unit == "kg"
    assert manual_ingredient("Coffee", "", catalog).amount is None
    for quantity in ("0 kg", "infinity", "two bags", "2 boxes"):
        with pytest.raises(ValueError):
            manual_ingredient("Coffee", quantity, catalog)


def test_fresh_conversation_preserves_plan_name_and_shopping() -> None:
    left, right = Workspace(), Workspace()
    left.username = "Demo Cook"
    left.shopping.add(item("carrot", "1", "piece"))
    left.new_conversation()
    assert left.username == "Demo Cook" and left.shopping.rows()
    assert not right.username and not right.shopping.rows()


def test_catalog_search_and_csv_export() -> None:
    catalog = load_catalog()
    recipes = search_recipes(catalog, " RED  lentil ")
    assert 0 < len(recipes) < len(catalog.recipes)
    plan = build_week(catalog, Preferences())
    rows = list(csv.DictReader(StringIO(export_plan(plan))))
    assert len(rows) == 21
    assert [(row["day"], row["meal"]) for row in rows] == [
        (slot.day, slot.meal) for slot in plan.slots
    ]
    assert all(row["recipe"] and row["estimated_cost_mad"] == "" for row in rows)


def test_plan_export_uses_current_price_estimates() -> None:
    plan = build_week(load_catalog(), Preferences())
    ingredient = plan.slots[0].option.ingredients[0]
    prices = (Price(ingredient.key, 2, ingredient.amount, ingredient.unit),)
    rows = list(csv.DictReader(StringIO(export_plan(plan, prices=prices))))
    assert rows[0]["estimated_cost_mad"] == "2.00"
    assert rows[0]["cost_status"] == "partial"


def test_shopping_export_preserves_quantities_and_treats_names_as_text() -> None:
    shopping = ShoppingList()
    shopping.add(item("Tea leaves", "250", "g"))
    shopping.add(item("Tea leaves", "1", "kg"))
    shopping.add(item("+Coffee", None, None))
    shopping.set_checked(("Tea leaves", "g"), True)
    rows = list(csv.DictReader(StringIO(export_shopping(shopping.rows()))))
    assert rows == [
        {"ingredient": "'+Coffee", "quantity": "", "unit": "", "checked": "no"},
        {"ingredient": "Tea leaves", "quantity": "1250", "unit": "g", "checked": "yes"},
    ]
