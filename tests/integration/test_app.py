"""Exercise the normal Streamlit entry point, widgets and session transitions."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.ui.state import WORKSPACE_KEY

APP_PATH = Path(__file__).resolve().parents[2] / "app.py"


def run_app() -> AppTest:
    return AppTest.from_file(str(APP_PATH), default_timeout=90).run()


def click(app: AppTest, label: str) -> None:
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def send(app: AppTest, message: str) -> None:
    app.chat_input[0].set_value(message).run()
    assert not app.exception


def test_assistant_initial_state_and_session_isolation() -> None:
    first, second = run_app(), run_app()
    assert not first.exception and not second.exception
    assert first.title[0].value == "AI Assistant"
    assert first.chat_input[0]
    assert {"Use my ingredients", "Budget meals", "Plan my week"} <= {
        button.label for button in first.button
    }
    click(first, "Settings")
    first.text_input(key="username_input").set_value("  Demo Cook  ")
    click(first, "Save")
    click(first, "AI Assistant")
    assert any("Hi, Demo Cook." in node.value for node in first.markdown)
    assert second.session_state[WORKSPACE_KEY].username == ""


def test_conversation_budget_context_navigation_and_new_conversation() -> None:
    app = run_app()
    click(app, "Budget meals")
    send(app, "100 MAD")
    workspace = app.session_state[WORKSPACE_KEY]
    result = workspace.history[-1].response
    assert result.model_version == "0.3.1"
    assert result.unverified and not result.recommendations
    assert workspace.conversation.preferences.budget.mad == 100
    click(app, "Explore Recipes")
    click(app, "AI Assistant")
    assert len(app.chat_message) == 4
    click(app, "New conversation")
    assert not app.chat_message
    assert workspace.conversation.preferences.budget.mad == 100


def test_catalog_search_full_width_details_and_return() -> None:
    app = run_app()
    click(app, "Explore Recipes")
    app.text_input(key="recipe_search").set_value("red lentil").run()
    count = len([button for button in app.button if button.label == "View details"])
    assert 0 < count < 30
    click(app, "View details")
    assert any(heading.value == "Ingredients" for heading in app.subheader)
    assert any(heading.value == "Preparation" for heading in app.subheader)
    click(app, "Back to recipes")
    assert app.text_input(key="recipe_search").value == "red lentil"
    app.text_input(key="recipe_search").set_value("nonexistent recipe").run()
    assert all(button.label != "View details" for button in app.button)


def test_catalog_return_keeps_results_page() -> None:
    app = run_app()
    click(app, "Explore Recipes")
    app.number_input(key="catalog_page").set_value(4).run()
    assert len([button for button in app.button if button.label == "View details"]) == 3
    click(app, "View details")
    click(app, "Back to recipes")
    assert app.number_input(key="catalog_page").value == 4


def test_shopping_export_enables_for_manual_items() -> None:
    app = run_app()
    click(app, "Shopping List")
    assert app.get("download_button")[0].proto.disabled
    app.text_input(key="shopping_name").set_value("Ground coffee")
    click(app, "Add")
    assert not app.get("download_button")[0].proto.disabled


def test_planner_replace_budget_shopping_and_settings_reset() -> None:
    app = run_app()
    click(app, "Plan my week")
    workspace = app.session_state[WORKSPACE_KEY]
    original = workspace.conversation.plan
    assert original.complete
    click(app, "Meal Planner")
    click(app, "Replace")
    assert workspace.conversation.plan is original
    click(app, "Cancel replacement")
    assert workspace.conversation.plan is original
    click(app, "Replace")
    click(app, "Confirm replacement")
    assert workspace.conversation.plan.slots[0] != original.slots[0]
    assert workspace.conversation.plan.slots[1:] == original.slots[1:]
    assert app.get("download_button")
    app.number_input(key="weekly_budget").set_value(400.0)
    click(app, "Save budget")
    assert workspace.conversation.preferences.budget.mad == 400
    assert not workspace.conversation.plan.budget_verified
    click(app, "Shopping List")
    app.text_input(key="shopping_name").set_value("Ground coffee")
    app.text_input(key="shopping_quantity").set_value("250 g")
    click(app, "Add")
    row = next(widget for widget in app.checkbox if widget.label.startswith("Ground coffee"))
    row.check().run()
    click(app, "Sync plan")
    assert next(widget for widget in app.checkbox if widget.label.startswith("Ground coffee")).value
    click(app, "Settings")
    click(app, "Reset session")
    click(app, "Keep session")
    assert workspace.conversation.plan
    click(app, "Reset session")
    click(app, "Confirm reset")
    fresh = app.session_state[WORKSPACE_KEY]
    assert fresh.conversation.plan is None and fresh.username == ""
    assert not fresh.history and not fresh.shopping.rows()
