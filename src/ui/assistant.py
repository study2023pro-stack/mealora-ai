"""An assistant workspace driven by structured conversation turns."""

import streamlit as st

from src.ui.backend import turn
from src.ui.components import plain_markdown, quantity_text, recipe_card
from src.ui.navigation import navigate
from src.ui.state import Workspace
from src.ui.theme import LOGO_URL

QUICK_ACTIONS = (
    ("Use my ingredients", ":material/grocery:"),
    ("Budget meals", ":material/payments:"),
    ("Plan my week", ":material/calendar_month:"),
)


def render(workspace: Workspace) -> None:
    submitted = None
    with st.container(key="assistant_workspace"):
        if not workspace.history:
            with st.container(key="assistant_welcome"):
                st.html(f'<div class="welcome-mark"><img src="{LOGO_URL}" alt="" width="72" height="72"></div>')
                st.header("What's cooking today?", text_alignment="center")
                if workspace.username:
                    st.markdown(f"Hi, {plain_markdown(workspace.username)}.", text_alignment="center")
                columns = st.columns(3, gap="small")
                for column, (label, icon) in zip(columns, QUICK_ACTIONS):
                    if column.button(label, icon=icon, width="stretch"):
                        submitted = label

        for index, entry in enumerate(workspace.history):
            with st.chat_message("user"):
                st.markdown(plain_markdown(entry.prompt))
            with st.chat_message("assistant", avatar=LOGO_URL):
                response = entry.response
                st.markdown(plain_markdown(response.message))
                candidates = response.recommendations or response.unverified
                for position, candidate in enumerate(candidates):
                    recipe_card(workspace, candidate.recipe, f"chat_{index}_{position}",
                                servings=candidate.servings, cost=candidate.cost)
                if response.plan:
                    with st.expander("Weekly menu"):
                        for day in dict.fromkeys(slot.day for slot in response.plan.slots):
                            st.markdown(f"**{day}**")
                            for slot in response.plan.slots:
                                if slot.day == day:
                                    name = slot.option.recipe.title if slot.option else slot.issue
                                    st.write(f"{slot.meal.capitalize()} · {name}")
                    if workspace.conversation.plan is response.plan:
                        st.button("Open meal planner", key=f"chat_plan_{index}", type="secondary",
                                  on_click=navigate, args=(workspace, "Meal Planner"))
                if response.shopping_list and response.kind == "shopping":
                    for ingredient in response.shopping_list:
                        st.write(f"{ingredient.name} · {quantity_text(ingredient.amount, ingredient.unit)}")
                    st.button("Open shopping list", key=f"chat_shopping_{index}",
                              on_click=navigate, args=(workspace, "Shopping List"))

        pending = workspace.conversation.pending
        if pending:
            with st.container(key="chat_pending", horizontal=True):
                if pending.proposed and st.button("Confirm replacement", type="primary"):
                    submitted = "confirm"
                if st.button("Cancel change"):
                    submitted = "cancel"

    prompt = st.chat_input("Ask about recipes or meal plans", key="chat_composer", max_chars=4000)
    if message := prompt or submitted:
        with st.spinner("Working on your request…"):
            turn(workspace, message)
        st.rerun()
