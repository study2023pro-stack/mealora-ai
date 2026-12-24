"""Shared catalog, recipe and cost presentation."""

from decimal import Decimal
from string import punctuation

import streamlit as st

from src.recommendation.budget import Cost
from src.recommendation.repository import Recipe
from src.ui.state import Workspace

MEAL_ICON = {
    "breakfast": ":material/wb_sunny:",
    "lunch": ":material/lunch_dining:",
    "dinner": ":material/dinner_dining:",
}
MARKDOWN_ESCAPES = str.maketrans({char: "\\" + char for char in punctuation})


def plain_markdown(text: str) -> str:
    return text.translate(MARKDOWN_ESCAPES)


def quantity_text(amount: Decimal | None, unit: str | None) -> str:
    if amount is None:
        return f"Quantity unknown ({unit})" if unit else "Quantity unknown"
    value = format(amount, ".3f").rstrip("0").rstrip(".")
    if value == "0" and amount:
        value = format(amount.normalize(), "f")
    return f"{value} {unit}" if unit else value


def cost_text(cost: Cost) -> str:
    if cost.status == "known":
        return f"Estimated cost · {cost.subtotal:.2f} MAD"
    if cost.status == "partial":
        return f"Priced subtotal · {cost.subtotal:.2f} MAD (incomplete)"
    return "Estimated cost unavailable"


def recipe_metadata(recipe: Recipe, servings: int) -> str:
    pieces = [recipe.meal.title()]
    if recipe.minutes is not None:
        pieces.append(f"{recipe.minutes} min")
    pieces.append(f"{servings} serving{'s' if servings != 1 else ''}")
    return " · ".join(pieces)


def diet_text(recipe: Recipe) -> str:
    return " · ".join(diet.replace("_", "-").capitalize() for diet in sorted(recipe.diets))


def open_recipe(workspace: Workspace, recipe_id: str) -> None:
    workspace.detail_origin = workspace.page
    workspace.page = "Explore Recipes"
    workspace.recipe_detail = recipe_id


def recipe_card(workspace: Workspace, recipe: Recipe, key: str, *,
                servings: int | None = None, cost: Cost | None = None) -> None:
    with st.container(key=f"recipe_card_{key}", border=True):
        st.html(f'<div class="recipe-mark {recipe.meal}" aria-hidden="true"></div>')
        st.caption(recipe_metadata(recipe, servings or recipe.servings))
        st.markdown(f"**{recipe.title}**")
        diets = diet_text(recipe)
        if diets:
            st.caption(diets)
        if cost:
            st.caption(cost_text(cost))
        st.button("View details", key=f"detail_{key}", icon=":material/arrow_forward:",
                  type="tertiary", on_click=open_recipe, args=(workspace, recipe.id))
