"""Connect Streamlit actions to the Phase 06 services and export formats."""

import csv
from dataclasses import replace
from decimal import Decimal
from io import StringIO
from unicodedata import normalize

import streamlit as st

from src.conversation.responses import Response
from src.conversation.service import Chatbot
from src.planning.shopping import ShoppingRow
from src.planning.weekly import Week
from src.recommendation.budget import Budget, Price, documented_prices, estimate_cost
from src.recommendation.repository import Catalog, Recipe
from src.ui.state import Turn, Workspace


def chatbot() -> Chatbot:
    if "mealora_service" not in st.session_state:
        st.session_state.mealora_service = Chatbot(full_shopping_quantities=True)
    return st.session_state.mealora_service


def turn(workspace: Workspace, prompt: str, *, record: bool = True) -> Response:
    response, updated = chatbot().turn(prompt, workspace.conversation)
    workspace.update_conversation(updated)
    if record:
        if workspace.username and not workspace.history and updated.awaiting == "meal_budget":
            response = replace(response, message=f"Of course, {workspace.username}! {response.message}")
        workspace.history.append(Turn(prompt, response))
        workspace.planner_notice = None
    return response


def save_weekly_budget(workspace: Workspace, amount: float | None) -> None:
    session = workspace.conversation
    budget = Budget(amount, "week") if amount is not None else None
    if amount is None and session.preferences.budget and session.preferences.budget.period == "meal":
        return
    if budget != session.preferences.budget:
        workspace.update_conversation(replace(
            session, preferences=replace(session.preferences, budget=budget), pending=None,
        ))


def search_recipes(catalog: Catalog, query: str) -> tuple[Recipe, ...]:
    words = query.casefold().split()
    return tuple(recipe for recipe in catalog.recipes if all(
        word in " ".join((recipe.title, recipe.meal, *sorted(recipe.diets),
                          *(item.name for item in recipe.ingredients))).casefold().replace("_", "-")
        for word in words
    ))


def current_plan_estimate(workspace: Workspace) -> tuple[str, Decimal | None]:
    session = workspace.conversation
    if not session.plan:
        return "Unavailable", None
    prices = (*documented_prices(), *session.prices)
    costs = [estimate_cost(slot.option.ingredients, prices)
             for slot in session.plan.slots if slot.option]
    subtotals = [cost.subtotal for cost in costs if cost.subtotal is not None]
    if not subtotals:
        return "Unavailable", None
    total = sum(subtotals, Decimal(0))
    if not session.plan.complete or any(cost.status != "known" for cost in costs):
        return "Priced subtotal · incomplete", total
    budget = session.preferences.budget
    if budget and budget.period == "week":
        return ("Within weekly limit" if total <= budget.mad else "Above weekly limit"), total
    return "Estimated ingredient cost", total


def _csv_text(value: str) -> str:
    normalized = normalize("NFKC", value).lstrip().lstrip("\ufeff").lstrip()
    if value.startswith(("\t", "\r", "\n")) or normalized.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export_plan(plan: Week, *, prices: tuple[Price, ...] | None = None) -> str:
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(("day", "meal", "recipe", "servings", "estimated_cost_mad", "cost_status", "issue"))
    for slot in plan.slots:
        option = slot.option
        cost = option.cost if option else None
        if option and prices is not None:
            cost = estimate_cost(option.ingredients, prices)
        writer.writerow((
            slot.day, slot.meal, _csv_text(option.recipe.title) if option else "",
            option.servings if option else "", cost.subtotal if cost else "",
            cost.status if cost else "unavailable", _csv_text(slot.issue or ""),
        ))
    return stream.getvalue()


def export_shopping(rows: tuple[ShoppingRow, ...]) -> str:
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(("ingredient", "quantity", "unit", "checked"))
    for row in rows:
        writer.writerow((_csv_text(row.name), row.amount, row.key[1], "yes" if row.checked else "no"))
    return stream.getvalue()
