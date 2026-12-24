"""Streamlit entry point for the Mealora AI workspace."""

import streamlit as st

from src.ui import assistant, planner, recipes, settings, shopping
from src.ui.navigation import sidebar
from src.ui.state import WORKSPACE_KEY, Workspace
from src.ui.theme import apply_theme

VIEWS = {
    "AI Assistant": assistant.render,
    "Explore Recipes": recipes.render,
    "Meal Planner": planner.render,
    "Shopping List": shopping.render,
    "Settings": settings.render,
}


def main() -> None:
    apply_theme()
    if WORKSPACE_KEY not in st.session_state:
        st.session_state[WORKSPACE_KEY] = Workspace()
    workspace = st.session_state[WORKSPACE_KEY]
    sidebar(workspace)
    st.title(workspace.page)
    VIEWS[workspace.page](workspace)


if __name__ == "__main__":
    main()
