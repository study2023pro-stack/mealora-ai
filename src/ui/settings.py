"""Appearance, profile and reset controls for the current session."""

import streamlit as st

from src.ui.state import WORKSPACE_KEY, Workspace


def _save_username(workspace: Workspace) -> None:
    workspace.username = " ".join(st.session_state.username_input.split())[:40]


def _reset(workspace: Workspace) -> None:
    for key in list(st.session_state):
        if key != "mealora_service":
            del st.session_state[key]
    st.session_state[WORKSPACE_KEY] = Workspace(page=workspace.page)
    st.session_state.reset_success = True


def render(workspace: Workspace) -> None:
    if st.session_state.pop("reset_success", False):
        st.success("Session reset.")
    with st.container(key="settings_general", border=True):
        st.subheader("General")
        with st.form("profile_form", border=False):
            username, action = st.columns((3, 1), vertical_alignment="bottom")
            username.text_input("Username (optional)", key="username_input", value=workspace.username,
                                max_chars=40, placeholder="Your name")
            saved = action.form_submit_button("Save", type="primary", on_click=_save_username,
                                              args=(workspace,), width="stretch")
        if saved:
            st.caption("Username saved." if workspace.username else "Username cleared.")
        language, currency = st.columns(2)
        language.markdown("**Language** · English")
        currency.markdown("**Currency** · MAD")

    with st.container(key="settings_appearance", border=True):
        st.subheader("Appearance")
        with st.container(horizontal=True):
            st.button("Light mode active", key="light_appearance", icon=":material/light_mode:", disabled=True)
            st.button("Dark mode", icon=":material/dark_mode:", disabled=True)

    with st.container(key="settings_session", border=True):
        st.subheader("Session")
        if workspace.reset_pending:
            st.warning("Reset your username, conversation, preferences, meal plan and shopping list?")
            with st.container(horizontal=True):
                st.button("Confirm reset", type="primary", on_click=_reset, args=(workspace,))
                st.button("Keep session", on_click=setattr, args=(workspace, "reset_pending", False))
        else:
            st.button("Reset session", icon=":material/restart_alt:", on_click=setattr,
                      args=(workspace, "reset_pending", True))
