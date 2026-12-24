"""Render the current seven-day plan and request guarded changes."""

import streamlit as st

from src.planning.weekly import DAYS
from src.recommendation.budget import documented_prices
from src.recommendation.repository import MEALS
from src.ui.backend import current_plan_estimate, export_plan, save_weekly_budget, turn
from src.ui.components import MEAL_ICON, diet_text, open_recipe
from src.ui.navigation import navigate
from src.ui.state import Workspace


def _plan_with_ai(workspace: Workspace) -> None:
    navigate(workspace, "AI Assistant")
    st.session_state.chat_composer = "Build a seven-day meal plan."


def _save_budget(workspace: Workspace) -> None:
    amount = st.session_state.weekly_budget
    try:
        save_weekly_budget(workspace, amount)
    except ValueError as exc:
        workspace.planner_notice = str(exc)
        return
    workspace.planner_notice = "Weekly budget saved." if amount is not None else "Weekly budget cleared."


def _replacement(workspace: Workspace, prompt: str) -> None:
    response = turn(workspace, prompt, record=False)
    workspace.planner_notice = response.message


def render(workspace: Workspace) -> None:
    session = workspace.conversation
    plan = session.plan
    budget = session.preferences.budget
    saved = float(budget.mad) if budget and budget.period == "week" else None
    estimate_label, estimate = current_plan_estimate(workspace)

    with st.container(key="planner_toolbar", border=True):
        controls, estimate_column, ai_column = st.columns((2.3, 1.2, 1.15),
                                                          vertical_alignment="bottom", gap="medium")
        with controls:
            with st.container(key="weekly_budget_controls", horizontal=True, vertical_alignment="bottom"):
                st.number_input("Weekly budget (MAD)", value=saved, min_value=0.0, max_value=1e9,
                                step=10.0, key="weekly_budget", placeholder="Set amount", width=155)
                st.button("Save budget", on_click=_save_budget, args=(workspace,))
        with estimate_column:
            st.caption("Estimated total")
            st.markdown(f"**{estimate:.2f} MAD**" if estimate is not None else "**Unavailable**")
            if estimate is not None:
                st.caption(estimate_label)
        with ai_column:
            st.button("Plan with AI", icon=":material/auto_awesome:", type="primary",
                      on_click=_plan_with_ai, args=(workspace,), width="stretch")

    if workspace.planner_notice:
        st.write(workspace.planner_notice)
    if plan and budget != plan.preferences.budget:
        st.caption("The saved budget applies to the next plan. Use Plan with AI to rebuild this menu.")

    def save_day() -> None:
        workspace.day = st.session_state.planner_day or workspace.day

    st.segmented_control("Day of the week", DAYS, default=workspace.day,
                         label_visibility="collapsed", key="planner_day", on_change=save_day)

    if not plan:
        st.info("No weekly plan yet. Use Plan with AI to fill the week.")
    elif not plan.complete:
        filled = sum(slot.option is not None for slot in plan.slots)
        st.caption(f"{filled} of 21 meals scheduled. {plan.reason or ''}")

    options = {slot.meal: slot for slot in plan.slots if slot.day == workspace.day} if plan else {}
    with st.container(key="planner_meals"):
        for meal, column in zip(MEALS, st.columns(3, gap="medium")):
            slot = options.get(meal)
            with column, st.container(key=f"planner_card_{meal}", border=True):
                st.caption(f"{MEAL_ICON[meal]}  {meal.title()}")
                if slot and slot.option:
                    recipe = slot.option.recipe
                    st.markdown(f"**{recipe.title}**")
                    st.caption(diet_text(recipe) or f"{slot.option.servings} servings")
                    st.button("View details", key=f"planner_recipe_{meal}", type="tertiary",
                              on_click=open_recipe, args=(workspace, recipe.id))
                    st.button("Replace", key=f"replace_{meal}", icon=":material/swap_horiz:",
                              on_click=_replacement, args=(workspace, f"Replace {workspace.day} {meal}"),
                              disabled=session.pending is not None)
                else:
                    st.write(slot.issue if slot else "No meal planned")

    pending = session.pending
    if pending:
        with st.container(key="replacement_confirmation", border=True):
            st.subheader("Replace a meal")
            if pending.proposed:
                recipe = next(slot.option.recipe for slot in pending.proposed.slots
                              if slot.day == pending.day and slot.meal == pending.meal)
                st.write(f"{pending.day} {pending.meal} · {recipe.title}")
            else:
                st.caption("Continue in the assistant to choose a recipe or cancel the request.")
            with st.container(horizontal=True):
                st.button("Confirm replacement", type="primary", disabled=pending.proposed is None,
                          on_click=_replacement, args=(workspace, "confirm"))
                st.button("Cancel replacement", on_click=_replacement, args=(workspace, "cancel"))

    with st.container(key="planner_actions", horizontal=True, horizontal_alignment="center"):
        st.button("Shopping List", key="planner_shopping", icon=":material/shopping_basket:",
                  on_click=navigate, args=(workspace, "Shopping List"), disabled=plan is None)
        prices = (*documented_prices(), *session.prices)
        st.download_button("Export meal plan", export_plan(plan, prices=prices) if plan else "",
                           file_name="mealora-meal-plan.csv", mime="text/csv",
                           icon=":material/download:", disabled=plan is None, on_click="ignore")
