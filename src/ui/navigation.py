"""Native navigation controls inside the persistent Streamlit shell."""

import streamlit as st

from src.ui.state import Workspace

PAGES = {
    "AI Assistant": ":material/chat_bubble:",
    "Explore Recipes": ":material/menu_book:",
    "Meal Planner": ":material/calendar_month:",
    "Shopping List": ":material/shopping_basket:",
    "Settings": ":material/settings:",
}


def navigate(workspace: Workspace, page: str) -> None:
    workspace.page = page
    workspace.recipe_detail = None
    workspace.reset_pending = False


def sidebar(workspace: Workspace) -> None:
    with st.sidebar:
        with st.container(key="mealora_nav"):
            st.button("New conversation", type="primary", icon=":material/add:",
                      width="stretch", on_click=workspace.new_conversation)
            with st.container(key="mealora_pages"):
                for page, icon in PAGES.items():
                    key = "nav_" + page.lower().replace(" ", "_")
                    st.button(
                        page, key=key, icon=icon, width="stretch",
                        type="primary" if workspace.page == page else "tertiary",
                        on_click=navigate, args=(workspace, page),
                    )
