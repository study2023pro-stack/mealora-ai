"""A compact, session-scoped checklist built from plan and manual quantities."""

import streamlit as st

from src.planning.shopping import ShoppingRow, manual_ingredient
from src.recommendation.repository import load_catalog
from src.ui.backend import export_shopping
from src.ui.components import plain_markdown, quantity_text
from src.ui.state import Workspace


def _checked(workspace: Workspace, row: ShoppingRow, key: str) -> None:
    workspace.shopping.set_checked(row.key, st.session_state[key])


def _item(workspace: Workspace, row: ShoppingRow) -> None:
    name = plain_markdown(row.name[:1].upper() + row.name[1:])
    unit = row.key[1]
    key = f"shop_check:{row.key!r}"
    st.session_state[key] = row.checked
    with st.container(horizontal=True, vertical_alignment="center", gap="xxsmall"):
        st.checkbox(f"{name} · {quantity_text(row.amount, unit)}", key=key,
                    on_change=_checked, args=(workspace, row, key), width="stretch")
        st.button("Remove", key=f"shop_remove:{row.key!r}", type="tertiary",
                  help=f"Remove {name}", on_click=workspace.shopping.remove, args=(row.key,))


def render(workspace: Workspace) -> None:
    with st.container(key="shopping_toolbar", border=True):
        progress_column, sync_column = st.columns((3, 1), vertical_alignment="center")
        with sync_column, st.container(horizontal=True, horizontal_alignment="right"):
            synced = st.button("Sync plan", icon=":material/sync:", on_click=workspace.sync_shopping)
        with progress_column:
            progress = st.empty()

    with st.form("shopping_form", clear_on_submit=True, border=False):
        name_column, quantity_column, action = st.columns((3, 2, 1), vertical_alignment="bottom")
        name = name_column.text_input("Ingredient", placeholder="e.g. Carrots", key="shopping_name", max_chars=80)
        quantity = quantity_column.text_input("Quantity", placeholder="e.g. 250 g", key="shopping_quantity",
                                              max_chars=35)
        submitted = action.form_submit_button("Add", type="primary", icon=":material/add:", width="stretch")
    if submitted:
        try:
            workspace.shopping.add(manual_ingredient(name, quantity, load_catalog()))
        except ValueError as exc:
            st.error(str(exc))

    rows = workspace.shopping.rows()
    st.download_button("Export shopping list", export_shopping(rows),
                       file_name="mealora-shopping-list.csv", mime="text/csv",
                       icon=":material/download:", disabled=not rows, on_click="ignore")
    checked = sum(row.checked for row in rows)
    progress.progress(checked / len(rows) if rows else 0.0,
                      text=f"Shopping progress · {checked} of {len(rows)} checked")
    if synced:
        st.caption("Shopping list synced." if workspace.conversation.plan else "No weekly plan to sync yet.")

    def save_filter() -> None:
        workspace.shopping_filter = st.session_state.shopping_filter or "All"

    st.segmented_control("Shopping list filter", ("All", "To buy", "Checked"),
                         default=workspace.shopping_filter, label_visibility="collapsed",
                         key="shopping_filter", on_change=save_filter)
    selected = workspace.shopping_filter
    visible = tuple(row for row in rows if selected == "All" or row.checked == (selected == "Checked"))
    if not visible:
        messages = {"All": "Add an ingredient or build a weekly plan to start your list.",
                    "To buy": "Nothing left to buy.", "Checked": "No checked items yet."}
        st.info(messages[selected])
        return

    with st.container(key="shopping_rows", height=min(430, 65 + ((len(visible) + 1) // 2) * 52),
                      border=True):
        columns = st.columns(2, gap="medium")
        split = (len(visible) + 1) // 2
        for column, items in zip(columns, (visible[:split], visible[split:])):
            with column:
                for row in items:
                    _item(workspace, row)
