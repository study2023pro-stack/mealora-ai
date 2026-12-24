"""Public session-in, response-and-session-out backend for Mealora AI."""

import re
from dataclasses import replace
from random import choice
from typing import Callable

from src.ai.preprocessing import normalize_text
from src.conversation.entities import extract
from src.conversation.responses import Response
from src.conversation.routing import (
    OUTSIDE, PREFERENCE, SCOPE, VAGUE_REQUEST, explicit_action, model_action, small_talk_action,
)
from src.conversation.state import PendingChange, Session
from src.planning.weekly import DAYS, build_week, plan_ingredients, replace_meal
from src.recommendation.budget import base_unit, documented_prices
from src.recommendation.engine import ALLERGEN_NOTE, recommend
from src.recommendation.repository import MEALS, Catalog, load_catalog

HELP = (
    "Ask for a recipe or a seven-day meal plan. You can add servings, diets, foods to "
    "exclude, pantry ingredients and a MAD budget. Example: 'Suggest a vegetarian dinner "
    "for 3 under 50 MAD.' Say 'reset' to clear the session."
)
OUT_OF_SCOPE = (
    "I help with cooking and meal planning. Try 'Suggest a quick dinner' or "
    "'Build a vegetarian meal plan for the week.'"
)
CLARIFY = "Would you like one recipe or a seven-day meal plan?"
INGREDIENT_QUESTION = "What ingredients do you have? You can separate them with commas."
BUDGET_QUESTION = "How much would you like to spend per meal, in MAD?"
PRICE_HELP = "Enter prices as 'prices: ingredient = amount MAD / quantity unit'."
CONFIRM = {"yes", "confirm", "yes please", "apply", "apply it", "go ahead", "yes do it"}
CANCEL = {"cancel", "no", "never mind", "nevermind", "cancel change", "cancel that",
          "cancel the change", "don't change it", "no thanks"}
RESET = {"reset", "reset conversation", "start over", "clear preferences", "clear session"}


def _load_candidate():
    from src.ai.inference import load_model

    return load_model(version="0.3.1")


def _cost_text(cost) -> str:
    if cost.status == "known":
        return f"Estimated ingredient cost {cost.subtotal:.2f} MAD."
    if cost.status == "partial":
        return f"Priced subtotal {cost.subtotal:.2f} MAD. Full cost is unverified."
    return "Full ingredient cost is unverified."


def _message(state: Session, kind: str, text: str, **kwargs) -> Response:
    if state.preferences.allergies and ALLERGEN_NOTE not in text:
        text = f"{text} {ALLERGEN_NOTE}"
    return Response(kind, text, **kwargs)


def _clarification_prompt(state: Session) -> str:
    if state.awaiting == "ingredients":
        return INGREDIENT_QUESTION
    if state.awaiting == "meal_budget":
        return BUDGET_QUESTION
    if state.focus == "recipes":
        return ("What should I change about the recipe suggestions? "
                "You can specify ingredients, servings or diet.")
    if state.focus == "week":
        return "Would you like to replace a meal in your plan or build a new weekly menu?"
    return CLARIFY


class Chatbot:
    """Own shared services only. Callers own and return the immutable Session."""

    def __init__(self, catalog: Catalog | None = None, *, model_loader: Callable = _load_candidate,
                 full_shopping_quantities: bool = False):
        self.catalog = catalog if catalog is not None else load_catalog()
        self.model_loader = model_loader
        self.full_shopping_quantities = full_shopping_quantities
        self._model = None

    def _predict(self, text: str):
        try:
            if self._model is None:
                self._model = self.model_loader()
            prediction = self._model.predict_intent(text)
            return {
                "intent": prediction.intent, "confidence": prediction.probability,
                "model_version": prediction.model_version, "model_unavailable": False,
            }, prediction
        except Exception:
            # A failure at the optional ML boundary cannot authorize a new action.
            self._model = None
            return {"model_unavailable": True}, None

    @staticmethod
    def _prices(state: Session):
        return (*documented_prices(), *state.prices)

    def turn(self, message: str, session: Session) -> tuple[Response, Session]:
        try:
            if not isinstance(message, str) or len(message) > 4000:
                raise ValueError("Expected a short text message.")
            text = normalize_text(message).replace("’", "'").strip(" .!?")
        except ValueError:
            return _message(session, "clarification", "Enter a meal-planning message under 4,000 characters."), session
        if text in RESET:
            return Response("greeting", "Conversation, preferences, prices and plan cleared."), Session()
        if text in CANCEL:
            pending = session.pending or session.awaiting
            message = "Pending request cancelled." if pending else "There is no pending change."
            if session.pending:
                message = "Pending change cancelled."
            return _message(session, "help", message), replace(session, pending=None, awaiting=None)
        if OUTSIDE.search(text):
            return _message(session, "unsupported", OUT_OF_SCOPE), session
        if action := small_talk_action(text):
            reply, _ = self._respond(action, session)
            return replace(reply, route="explicit"), session
        if session.pending and not session.unresolved_allergy:
            return self._edit(text, session)
        if text in CONFIRM:
            return _message(session, "clarification", "There is no pending change to confirm."), session

        if not session.unresolved_allergy and VAGUE_REQUEST.fullmatch(text):
            return _message(session, "clarification", _clarification_prompt(session)), session

        model_text = text
        contextual_action = None
        if not session.unresolved_allergy:
            if text in {"budget meals", "use my ingredients"}:
                diagnostics, _ = self._predict(text)
                budget_prompt = text == "budget meals"
                updated = replace(session, awaiting="meal_budget" if budget_prompt else "ingredients")
                return _message(updated, "clarification", _clarification_prompt(updated), **diagnostics), updated
            if session.awaiting == "meal_budget" and (amount := re.fullmatch(
                r"([+-]?\d+(?:[.,]\d+)?)\s*(?:mad|dirhams?)?(?:\s+(?:per|a) meal)?", text,
            )):
                text = f"suggest meals under {amount[1]} mad per meal"
            if session.awaiting == "ingredients" and not explicit_action(text, has_plan=session.plan is not None):
                catalog_terms = re.split(r"\s*(?:,|\band\b)\s*", text)
                known = self.catalog.ingredient_keys
                if re.match(r"^(?:i have|i've got|we have|i only have)\b", text):
                    contextual_action = "recipes"
                elif all(self.catalog.ingredient_key(term) in known
                         or self.catalog.ingredient_key(term.rstrip("s")) in known for term in catalog_terms):
                    text = "i have " + text
                    contextual_action = "recipes"

        action = explicit_action(text, has_plan=session.plan is not None) or contextual_action
        if action == "nutrition" and not re.search(r"\ballerg\w*\b", text):
            diagnostics, _ = self._predict(text)
            reply, _ = self._respond(action, session)
            return replace(reply, **diagnostics, route="explicit"), session
        if action == "edit" and not session.unresolved_allergy:
            diagnostics, _ = self._predict(text)
            reply, updated = self._edit(text, session)
            return replace(reply, **diagnostics, route="explicit"), updated
        try:
            entities = extract(text, session.preferences, self.catalog, weekly_request=action == "week")
        except ValueError as exc:
            if re.search(r"\ballerg\w*\b", text):
                updated = replace(session, unresolved_allergy=True, pending=None)
                return _message(updated, "clarification", f"{exc} {ALLERGEN_NOTE}"), updated
            return _message(session, "clarification", str(exc)), session
        if session.unresolved_allergy and not entities.allergy_named:
            return _message(session, "clarification", "Name an allergen the catalog can screen "
                            f"before asking for meals, or reset to clear this session. {ALLERGEN_NOTE}"), session
        if not (action or SCOPE.search(text) or entities.changed):
            if session.awaiting or session.focus:
                return _message(session, "clarification", _clarification_prompt(session)), session
            return _message(session, "unsupported", OUT_OF_SCOPE), session
        diagnostics, prediction = self._predict(model_text)
        if entities.duration is not None and action in {None, "recipes", "random_recipe"}:
            action = "week"
        if action == "week" and re.search(
            r"\b(?:only|just)\s+(?:breakfast|lunch|dinner)\b|"
            r"\b(?:plan|schedule)\s+(?:breakfasts|lunches|dinners)\b", text,
        ):
            return _message(session, "clarification", "The seven-day planner fills breakfast, lunch and dinner. "
                            "Would you like the complete plan?", **diagnostics), session
        route = "explicit"
        if action is None:
            action = model_action(text, prediction)
            route = "model"
        if action is None and (
            (entities.changed and (PREFERENCE.search(text) or not entities.text))
            or (session.unresolved_allergy and entities.allergy_named)
        ):
            action = session.focus or "preferences"
            route = "context"
        if action is None:
            kind = "error" if diagnostics["model_unavailable"] else "clarification"
            return _message(session, kind, _clarification_prompt(session), **diagnostics), session

        price_table = {(p.ingredient, base_unit(p.unit)[0]): p for p in session.prices}
        for price in entities.prices:
            price_table[(price.ingredient, base_unit(price.unit)[0])] = price
        updated = replace(session, preferences=entities.prefs, prices=tuple(price_table.values()),
                          duration=entities.duration if action == "week" else session.duration,
                          unresolved_allergy=False, awaiting=None)
        if action == "budget" and entities.prices and session.focus in {"recipes", "week"}:
            action = session.focus
        reply, updated = self._respond(action, updated)
        return replace(reply, **diagnostics, route=route), updated

    def _respond(self, action: str, state: Session) -> tuple[Response, Session]:
        if action in {"recipes", "random_recipe"}:
            state = replace(state, focus="recipes")
            random_recipe = action == "random_recipe"
            result = recommend(
                self.catalog, state.preferences, self._prices(state),
                limit=len(self.catalog.recipes) if random_recipe else 3,
            )
            if result.options:
                options = result.options
                if random_recipe:
                    options = (choice(options),)
                    text = f"Try {options[0].recipe.title}. "
                else:
                    text = f"Found {len(options)} compatible recipe option(s). "
                text += _cost_text(options[0].cost)
                if state.preferences.budget:
                    text += " The estimates are within the meal budget."
                return _message(state, "recipes", text, recommendations=options), state
            if result.unverified:
                names = ", ".join(result.unverified[0].cost.missing)
                return _message(state, "budget", f"{result.reason} The first option needs prices for {names}. "
                                f"{PRICE_HELP}", unverified=result.unverified[:3]), state
            return _message(state, "budget" if state.preferences.budget else "recipes", result.reason), state
        if action == "week":
            plan = build_week(self.catalog, state.preferences, self._prices(state))
            state = replace(state, plan=plan, focus="week", duration=7)
            filled = sum(slot.option is not None for slot in plan.slots)
            text = f"Filled {filled} of 21 meal slots."
            if plan.complete:
                text += f" {_cost_text(plan.cost)}"
                if plan.budget_verified:
                    text += " The complete plan fits the supplied budget."
            else:
                text += f" {plan.reason} The full plan is unverified."
                if plan.unpriced and state.preferences.budget:
                    text += f" {PRICE_HELP}"
            ingredients = plan_ingredients(plan.slots) if self.full_shopping_quantities else plan.shopping_list
            return _message(state, "week", text, plan=plan, shopping_list=ingredients), state
        if action == "budget":
            budget = state.preferences.budget
            current = (f"Saved budget is {budget.mad:.2f} MAD per {budget.period}."
                       if budget else "Give a MAD amount and say per meal or per week.")
            if state.prices:
                current += f" {len(state.prices)} user price entries available."
            return _message(state, "budget", f"{current} {PRICE_HELP}"), state
        if action == "shopping":
            if state.plan is None:
                return _message(state, "clarification", "Create a weekly plan first so I can list its ingredients."), state
            if self.full_shopping_quantities:
                return _message(state, "shopping", "Ingredient quantities for the filled meal slots.",
                                shopping_list=plan_ingredients(state.plan.slots)), state
            return _message(state, "shopping", "Ingredient quantities for the filled meal slots. "
                            "Items on your pantry list are omitted; check how much you have.",
                            shopping_list=state.plan.shopping_list), state
        if action == "nutrition":
            return _message(state, "unsupported", "The catalog has no sourced nutrition values to report."), state
        if action == "greeting":
            return _message(state, "greeting", "Hello! What would you like to cook or plan?"), state
        if action == "identity":
            return _message(state, "help", "I'm Mealora AI, your meal-planning assistant. "
                            "I suggest recipes from the catalog, build seven-day menus and "
                            "help you plan around your ingredients, dietary preferences and MAD budget."), state
        if action == "language":
            return _message(state, "help", "English is the supported language for recipes and meal plans. "
                            "I can recognize greetings like 'bonjour'. For meal requests, "
                            "try 'Suggest a quick dinner' in English."), state
        if action == "goodbye":
            return _message(state, "goodbye", "Goodbye. Say 'reset' to clear your preferences."), state
        if action == "preferences":
            return _message(state, "help", "Preferences saved for this session. What would you like to cook or plan?"), state
        return _message(state, "help", HELP), state

    def _edit(self, text: str, state: Session) -> tuple[Response, Session]:
        if re.search(r"\ballerg\w*\b", text):
            updated = replace(state, unresolved_allergy=True, pending=None)
            return _message(updated, "clarification",
                            f"Please state the allergy separately before changing the plan. {ALLERGEN_NOTE}"), updated
        if state.plan is None:
            return _message(state, "clarification", "Create a seven-day plan before replacing a meal."), state
        if re.search(r"\b(?:budget|mad|servings?|without|avoid)\b", text):
            return _message(state, "clarification", "Set the new limits first and rebuild the plan, "
                            "or choose a replacement within the existing limits."), replace(state, pending=None)
        if replace(state.preferences, meal=None) != replace(state.plan.preferences, meal=None):
            return _message(state, "clarification", "Preferences changed since the plan was made. "
                            "Build a new plan with the current constraints before replacing a meal."), replace(state, pending=None)
        pending = state.pending or PendingChange(None, None)
        if text in CONFIRM:
            if pending.proposed is None:
                return _message(state, "confirmation", "Which day and meal should I replace?"), state
            state = replace(state, plan=pending.proposed, pending=None, focus="week")
            return _message(state, "week", "Confirmed. The selected meal was replaced.", plan=state.plan), state
        days = [day for day in DAYS if re.search(rf"\b{day.casefold()}\b", text)]
        meals = [meal for meal in MEALS if re.search(rf"\b{meal}\b", text)]
        if len(days) > 1 or len(meals) > 1:
            state = replace(state, pending=PendingChange(None, None))
            return _message(state, "confirmation", "Please choose one day and one meal slot."), state
        day = days[0] if days else pending.day
        meal = meals[0] if meals else pending.meal
        target = pending.ingredient_or_title
        if match := re.search(r"\b(?:with|to) (.+)$", text):
            target = self.catalog.ingredient_key(match[1])
        if day is None or meal is None:
            state = replace(state, pending=PendingChange(meal, day, ingredient_or_title=target))
            return _message(state, "confirmation", "Which day and meal should I replace? "
                            "I will show the replacement before applying it."), state
        index = DAYS.index(day) * len(MEALS) + MEALS.index(meal)
        revised = replace_meal(self.catalog, state.plan, index, self._prices(state), target=target)
        if revised is None:
            return _message(state, "confirmation", "No replacement matches that choice and the plan constraints. "
                            "Choose another slot or cancel."), replace(state, pending=PendingChange(meal, day))
        option = revised.slots[index].option
        state = replace(state, pending=PendingChange(meal, day, revised, target))
        return _message(state, "confirmation", f"Replace {day} {meal} with {option.recipe.title}? "
                        "Reply 'confirm' or 'cancel'.", recommendations=(option,)), state
