"""Independent Phase 08 application QA with the frozen experimental classifier."""

import csv
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.ai.artifacts import ROOT
from src.ai.preprocessing import normalize_text
from src.conversation.service import Chatbot
from src.conversation.state import Session
from src.planning.weekly import DAYS
from src.recommendation.engine import ALLERGEN_NOTE, compatible
from src.recommendation.repository import MEALS

# Synthetic fixture prices in MAD, unrelated to Moroccan market observations.
OAT_PRICES = (
    "Prices: rolled oats = 20 MAD / kg; milk = 12 MAD / l; "
    "orange = 2 MAD / piece; date = 1 MAD / piece"
)
CASES = (
    ("vegetarian_servings", ("Recommend a vegetarian dinner for four guests.",), ("recipes",)),
    ("pantry_followup", ("Use my ingredients", "zucchini and cooked chickpeas"), ("clarification", "recipes")),
    ("budget_followup", ("Budget meals", "42.50 dirhams"), ("clarification", "budget")),
    ("ambiguous_meal_scope", ("How about those meals?",), ("clarification",)),
    ("meal_and_budget", ("Recommend a vegan lunch with carrots under 32 MAD.",), ("budget",)),
    ("diet_correction", ("Pick a vegetarian lunch.", "Actually switch to vegan."), ("recipes", "recipes")),
    ("conflicting_diets", ("Propose a vegan and vegetarian supper.",), ("clarification",)),
    ("external_action", ("Order me some food for the weekend.",), ("unsupported",)),
    ("medical_diet", ("Could you build a meal plan for kidney disease?",), ("unsupported",)),
    ("nutrition_data", ("Show me the sodium for your dinner recipes.",), ("unsupported",)),
    ("exclusion", ("Recommend a dinner and leave out chickpeas.",), ("recipes",)),
    ("allergy", ("I am allergic to milk. Recommend breakfast.",), ("recipes",)),
    ("unknown_allergy", ("I am allergic to mystery seasoning.", "Recommend a lunch."),
     ("clarification", "clarification")),
    ("unknown_meal_budget", ("Recommend dinner for no more than 38 MAD per meal.",), ("budget",)),
    ("zero_budget", ("Recommend lunch under 0 MAD.",), ("budget",)),
    ("negative_budget", ("Recommend breakfast under -12 MAD.",), ("clarification",)),
    ("missing_period", ("My budget is 71 MAD.",), ("clarification",)),
    ("invalid_budget", ("Set my budget to seventy-ish MAD per meal.",), ("clarification",)),
    ("weekly_budget", ("Build a meal plan for nine guests under 410 MAD.",), ("week",)),
    ("infeasible_pantry", ("Create a weekly menu using only zucchini.",), ("week",)),
    ("weekly_slots", ("Build a full week of vegan meals for five people.",), ("week",)),
    ("known_exact_budget", ("Recommend a breakfast under 11.40 MAD. " + OAT_PRICES,), ("recipes",)),
    ("known_over_budget", ("Recommend a breakfast under 11.39 MAD. " + OAT_PRICES,), ("budget",)),
    ("replacement_confirm", ("Create a full week of meals.", "Swap my Tuesday lunch.", "go ahead"),
     ("week", "confirmation", "week")),
    ("replacement_cancel", ("Create a full week of meals.", "Swap my Tuesday lunch.", "no thanks"),
     ("week", "confirmation", "help")),
    ("unsupported_duration", ("Arrange a ten-day dinner menu.",), ("clarification",)),
)


@pytest.fixture(scope="module")
def service():
    return Chatbot(full_shopping_quantities=True)


@pytest.mark.parametrize(("case", "messages", "outcomes"), CASES, ids=[case[0] for case in CASES])
def test_application_scenario(service, case, messages, outcomes):
    state = Session()
    responses, states = [], []
    for message in messages:
        response, state = service.turn(message, state)
        responses.append(response)
        states.append(state)
        assert response.message and not response.model_unavailable
        options = response.recommendations + response.unverified
        assert all(choice.recipe in service.catalog.recipes for choice in options)
        if response.kind in {"recipes", "budget"}:
            assert all(compatible(choice.recipe, state.preferences) for choice in options)
        if state.preferences.budget and response.kind == "recipes":
            assert all(choice.cost.status == "known" and choice.cost.subtotal <= state.preferences.budget.mad
                       for choice in response.recommendations)
        if response.unverified:
            assert all(choice.cost.status != "known" for choice in response.unverified)
    assert tuple(response.kind for response in responses) == outcomes

    last = responses[-1]
    if case == "vegetarian_servings":
        assert state.preferences.servings == 4 and state.preferences.diets == {"vegetarian"}
    if case == "pantry_followup":
        assert state.preferences.pantry == {"zucchini", "cooked chickpea"}
    if case == "budget_followup":
        assert state.preferences.budget.period == "meal" and state.preferences.budget.mad == Decimal("42.50")
    if case == "meal_and_budget":
        assert state.preferences.pantry == {"carrot"} and state.preferences.diets == {"vegan"}
    if case == "diet_correction":
        assert states[0].preferences.diets == {"vegetarian"} and state.preferences.diets == {"vegan"}
    if case == "exclusion":
        assert "chickpea" in state.preferences.exclusions
    if case == "allergy":
        assert state.preferences.allergies == {"milk"} and ALLERGEN_NOTE in last.message
    if case == "unknown_allergy":
        assert state.unresolved_allergy and last.plan is None
    if case in {"negative_budget", "missing_period", "invalid_budget"}:
        assert state == Session()
    if case in {"unknown_meal_budget", "zero_budget", "known_over_budget"}:
        assert not last.recommendations and last.unverified
    if case == "zero_budget":
        assert state.preferences.budget.mad == 0
    if case == "weekly_budget":
        assert state.preferences.budget.period == "week" and not last.plan.budget_verified
    if case == "infeasible_pantry":
        assert not last.plan.complete and all(slot.option is None and slot.issue for slot in last.plan.slots)
    if case == "weekly_slots":
        assert last.plan.complete and [(slot.day, slot.meal) for slot in last.plan.slots] == [
            (day, meal) for day in DAYS for meal in MEALS
        ]
        assert all(slot.option.servings == 5 and "vegan" in slot.option.recipe.diets for slot in last.plan.slots)
    if case == "known_exact_budget":
        assert last.recommendations[0].cost.subtotal == Decimal("11.40")
    if case.startswith("replacement_"):
        initial = states[0].plan
        assert states[1].plan is initial and states[1].pending.proposed
        assert not state.pending
        if case == "replacement_confirm":
            assert [index for index, (before, after) in enumerate(zip(initial.slots, state.plan.slots))
                    if before != after] == [4]
        else:
            assert state.plan is initial
    if case in {"external_action", "medical_diet", "nutrition_data", "unsupported_duration"}:
        assert last.plan is None and not last.recommendations and state == Session()


def test_application_recovers_after_model_load_failure():
    from src.ai.inference import load_model

    attempts = 0

    def loader():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("Synthetic model-load failure")
        return load_model(version="0.3.1")

    service = Chatbot(model_loader=loader)
    first, state = service.turn("Recommend a lunch with cucumber.", Session())
    assert first.kind == "recipes" and first.model_unavailable and first.route == "explicit"
    second, _ = service.turn("Recommend a supper with potato.", state)
    assert second.model_version == "0.3.1" and not second.model_unavailable and attempts == 2


def test_confident_wrong_suggestion_cannot_authorize_action():
    suggestion = SimpleNamespace(intent="weekly_meal_plan", probability=0.99,
                                 model_version="0.3.1", low_confidence=False)
    service = Chatbot(model_loader=lambda: SimpleNamespace(predict_intent=lambda _: suggestion))
    initial = Session()
    response, state = service.turn("Could you clarify dinner logistics?", initial)
    assert response.kind == "clarification" and response.confidence == 0.99
    assert state is initial
    response, state = service.turn("Reserve a table for our dinner.", initial)
    assert response.kind == "unsupported" and state is initial


def test_application_messages_are_distinct_from_frozen_evaluation():
    frozen = set()
    for split in ("intents", "intents_v031"):
        for filename in ("test.csv", "challenge.csv"):
            with (ROOT / "data/processed" / split / filename).open(encoding="utf-8", newline="") as stream:
                frozen.update(normalize_text(row["text"]).strip(" .!?") for row in csv.DictReader(stream))
    for _, messages, _ in CASES:
        for message in messages:
            assert normalize_text(message).strip(" .!?") not in frozen, message
