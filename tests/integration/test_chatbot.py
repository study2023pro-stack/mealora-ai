from types import SimpleNamespace

import pytest

from src.conversation.service import Chatbot, Session
from src.recommendation.repository import load_catalog


def suggestion(intent, *, low=False):
    return SimpleNamespace(
        intent=intent, probability=0.51 if low else 0.98,
        low_confidence=low, model_version="0.3.1",
    )


def chatbot(intent="recommend_recipe", *, low=False):
    return Chatbot(model_loader=lambda: SimpleNamespace(
        predict_intent=lambda text: suggestion(intent, low=low),
    ))


@pytest.mark.parametrize("text", ["", "   ", None, 25])
def test_invalid_messages_leave_session_unchanged(text):
    session = Session()
    reply, updated = chatbot().turn(text, session)
    assert reply.kind == "clarification" and updated is session


def test_confident_unsupported_and_uncertain_scope():
    session = Session()
    reply, updated = chatbot("weekly_meal_plan").turn("Book a hotel with dinner included.", session)
    assert reply.kind == "unsupported" and updated is session
    reply, updated = chatbot(low=True).turn("Something about the meals?", session)
    assert reply.kind == "clarification" and updated is session
    assert reply.model_version == "0.3.1"
    reply, updated = chatbot(low=True).turn("I'm craving something hot for dinner.", session)
    assert reply.kind == "clarification" and updated is session


def test_time_limit_isnt_a_budget_and_weekly_budget_is_explicit():
    service = chatbot()
    reply, state = service.turn("Suggest lunch in under 16 minutes.", Session())
    assert reply.kind == "recipes" and reply.recommendations
    assert state.preferences.budget is None and state.preferences.max_minutes == 16
    assert all(item.recipe.minutes <= 16 for item in reply.recommendations)
    reply, updated = service.turn("My budget is 100 MAD.", Session())
    assert reply.kind == "clarification" and updated == Session()


@pytest.mark.parametrize("message", [
    "Set my weekly budget to thirty MAD.",
    "Suggest dinner under 1e3 MAD.",
    "Suggest dinner under 40..5 MAD.",
    "Set my weekly budget to 50..5 MAD.",
    "Weekly budget 50..5 MAD.",
    "Prices: 7 = 3 MAD / kg",
])
def test_malformed_amount_requests_ask_for_clarification(message):
    session = Session()
    response, updated = chatbot().turn(message, session)
    assert response.kind == "clarification" and updated is session


def test_meal_plan_budget_uses_weekly_period():
    response, updated = chatbot().turn("Build a meal plan under 120 MAD.", Session())
    assert response.kind == "week" and not response.plan.budget_verified
    assert updated.preferences.budget.period == "week"
    assert updated.preferences.budget.mad == 120


def test_allergy_during_replacement_blocks_meal_actions_until_screened():
    service = chatbot()
    _, original = service.turn("Build a seven-day plan.", Session())
    _, pending = service.turn("Replace Monday breakfast.", original)
    response, paused = service.turn("I have an allergy.", pending)
    assert response.kind == "clarification" and paused.unresolved_allergy
    assert paused.plan is original.plan and paused.pending is None
    response, unchanged = service.turn("Suggest a lunch.", paused)
    assert response.kind == "clarification" and unchanged is paused


def test_medical_diet_request_does_not_build_a_generic_plan():
    session = Session()
    response, updated = chatbot().turn("Build a weekly meal plan for diabetes.", session)
    assert response.kind == "unsupported" and updated is session


def test_preferences_exclusions_and_session_isolation():
    service = chatbot()
    left, right = Session(), Session()
    reply, left = service.turn("Suggest a vegetarian dinner without garlic for 3 people.", left)
    assert reply.kind == "recipes" and all(item.servings == 3 for item in reply.recommendations)
    assert "garlic" in left.preferences.exclusions
    assert not any(i.key == "garlic" for item in reply.recommendations for i in item.ingredients)
    _, left = service.turn("Actually, make it vegan. Allow garlic again.", left)
    assert left.preferences.diets == {"vegan"} and not left.preferences.exclusions
    assert not right.preferences.diets and right.preferences.servings == 2
    _, left = service.turn("Reset conversation", left)
    assert left == right == Session()


def test_budget_and_pantry_parsing_and_unpriced_status():
    service = chatbot()
    reply, state = service.turn("Suggest dinner using red lentils and carrots under 25 MAD.", Session())
    assert state.preferences.pantry == {"red lentil", "carrot"}
    assert state.preferences.budget.period == "meal"
    assert reply.kind == "budget" and reply.unverified and not reply.recommendations
    _, state = service.turn("Budget 300 MAD per week", state)
    assert state.preferences.budget.period == "week"
    reply, updated = service.turn("Suggest lunch under -20 MAD", state)
    assert reply.kind == "clarification" and updated is state


def test_plan_confirmation_cancellation_and_context():
    service = chatbot("meal_plan_adjustment")
    reply, session = service.turn("Build a seven-day vegetarian meal plan.", Session())
    assert reply.kind == "week" and len(reply.plan.slots) == 21 and reply.plan.complete
    original = session.plan
    reply, session = service.turn("Replace dinner in my plan.", session)
    assert reply.kind == "confirmation" and session.plan is original
    reply, session = service.turn("Friday", session)
    assert reply.kind == "confirmation" and session.plan is original
    _, session = service.turn("cancel", session)
    assert session.plan is original and session.pending is None
    _, session = service.turn("Replace Friday dinner", session)
    reply, session = service.turn("yes", session)
    assert reply.kind == "week" and session.plan.slots[14] != original.slots[14]
    assert session.plan.slots[:14] == original.slots[:14]


def test_known_user_prices_and_allergy_warning():
    service = chatbot()
    recipe = next(r for r in load_catalog().recipes if r.title == "Red lentil and carrot pot")
    metric_units = {"g": "kg", "ml": "l"}
    prices = "; ".join(f"{i.key}=1 MAD/1 {metric_units.get(i.unit, i.unit)}"
                       for i in recipe.ingredients)
    reply, session = service.turn(
        f"Suggest a vegan dinner using red lentils and carrots under 25 MAD. Prices: {prices}",
        Session(),
    )
    assert reply.kind == "recipes" and reply.recommendations
    assert all(item.cost.status == "known" for item in reply.recommendations)
    assert all(item.cost.subtotal <= 25 for item in reply.recommendations)
    reply, session = service.turn("I am allergic to peanuts.", session)
    assert "peanuts" in session.preferences.allergies
    assert "cannot guarantee" in reply.message


def test_unresolved_allergy_blocks_meal_routing_until_resolved():
    service = chatbot()
    reply, state = service.turn("I am allergic to shellfish.", Session())
    assert reply.kind == "clarification" and state.unresolved_allergy
    reply, updated = service.turn("Suggest dinner.", state)
    assert reply.kind == "clarification" and not reply.recommendations and updated is state
    reply, updated = service.turn("I am allergic to fish.", state)
    assert not updated.unresolved_allergy and updated.preferences.allergies == {"fish"}
    assert "cannot guarantee" in reply.message


def test_period_only_update_and_natural_cancellation():
    service = chatbot()
    reply, state = service.turn("100 MAD per meal", Session())
    assert reply.kind == "budget" and state.preferences.budget.period == "meal"
    reply, state = service.turn("cancel the change", state)
    assert reply.kind == "help" and state.preferences.budget.mad == 100
    reply, state = service.turn("Set my weekly budget to 300 MAD", state)
    assert reply.kind == "budget" and state.preferences.budget.period == "week"
    reply, state = service.turn("Suggest dinner under 28.", state)
    assert reply.kind == "budget" and state.preferences.budget.mad == 28
    assert state.preferences.budget.period == "meal"


def test_model_failure_uses_only_explicit_routes_and_can_retry():
    def unavailable():
        raise RuntimeError("Artifact load failed.")

    service = Chatbot(model_loader=unavailable)
    reply, _ = service.turn("Suggest dinner.", Session())
    assert reply.kind == "recipes" and reply.model_unavailable
    reply, _ = service.turn("Something to eat?", Session())
    assert reply.kind == "error" and reply.model_unavailable


def test_real_bilstm_explicit_version():
    reply, _ = Chatbot().turn("Suggest a quick dinner without tomatoes.", Session())
    assert reply.model_version == "0.3.1" and reply.confidence is not None
    assert reply.kind == "recipes" and reply.recommendations


def test_quick_actions_keep_the_question_context():
    service = chatbot()
    reply, state = service.turn("Use my ingredients", Session())
    assert reply.kind == "clarification"
    reply, state = service.turn("red lentils and carrots", state)
    assert state.preferences.pantry == {"red lentil", "carrot"}
    assert reply.recommendations
    reply, state = service.turn("Budget meals", state)
    assert reply.kind == "clarification"
    reply, state = service.turn("100 MAD", state)
    assert state.preferences.budget.mad == 100 and reply.unverified
    reply, new_state = service.turn("Book a hotel", state)
    assert reply.kind == "unsupported" and new_state is state
