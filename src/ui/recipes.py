"""Search the catalog and open a full-workspace recipe view."""

import streamlit as st

from src.recommendation.budget import documented_prices, estimate_cost
from src.recommendation.repository import Recipe, load_catalog
from src.ui.backend import search_recipes
from src.ui.components import cost_text, diet_text, quantity_text, recipe_card, recipe_metadata, recipe_photo
from src.ui.navigation import navigate
from src.ui.state import Workspace

PAGE_SIZE = 9


def _search_changed(workspace: Workspace) -> None:
    workspace.recipe_search = st.session_state.recipe_search
    workspace.recipe_page = 1
    st.session_state.catalog_page = 1


def render(workspace: Workspace) -> None:
    catalog = load_catalog()
    if workspace.recipe_detail:
        recipe = next((recipe for recipe in catalog.recipes if recipe.id == workspace.recipe_detail), None)
        if recipe:
            _details(workspace, recipe)
            return
        workspace.recipe_detail = None

    with st.container(key="catalog_toolbar"):
        st.text_input("Search recipes", value=workspace.recipe_search, key="recipe_search",
                      max_chars=200,
                      placeholder="Search by recipe, ingredient or meal",
                      on_change=_search_changed, args=(workspace,))
    results = search_recipes(catalog, workspace.recipe_search)
    if not results:
        st.info("No recipes match that search. Try another dish or ingredient.")
        return
    pages = (len(results) + PAGE_SIZE - 1) // PAGE_SIZE
    st.caption(f"{len(results)} {'recipe' if len(results) == 1 else 'recipes'}")
    page = min(workspace.recipe_page, pages)
    visible = results[(page - 1) * PAGE_SIZE : page * PAGE_SIZE]
    with st.container(key="catalog_grid"):
        for start in range(0, len(visible), 3):
            for column, recipe in zip(st.columns(3, gap="medium"), visible[start : start + 3]):
                with column:
                    recipe_card(workspace, recipe, recipe.id)
    if pages > 1:
        def save_page() -> None:
            workspace.recipe_page = st.session_state.catalog_page

        with st.container(key="catalog_pagination", horizontal=True, horizontal_alignment="center"):
            st.number_input("Results page", min_value=1, max_value=pages, value=page,
                            width=145, key="catalog_page", on_change=save_page)


def _details(workspace: Workspace, recipe: Recipe) -> None:
    origin = workspace.detail_origin
    back = "Back to recipes" if origin == "Explore Recipes" else f"Back to {origin.lower()}"
    st.button(back, icon=":material/arrow_back:", type="tertiary",
              on_click=navigate, args=(workspace, origin))
    with st.container(key="recipe_detail_surface", border=True):
        st.header(recipe.title)
        meta = recipe_metadata(recipe, recipe.servings)
        if diets := diet_text(recipe):
            meta += f" · {diets}"
        st.caption(meta)
        recipe_photo(recipe.meal, detail=True)
        st.divider()
        ingredients, preparation = st.columns((2, 3), gap="large")
        with ingredients:
            st.subheader("Ingredients")
            for item in recipe.ingredients:
                st.write(f"**{item.name.capitalize()}** · {quantity_text(item.amount, item.unit)}")
        with preparation:
            st.subheader("Preparation")
            st.markdown("\n".join(f"{number}. {step}" for number, step in enumerate(recipe.instructions, 1)))
        st.divider()
        cost_column, nutrition = st.columns(2, gap="large")
        with cost_column:
            st.subheader("Cost")
            prices = (*documented_prices(), *workspace.conversation.prices)
            st.write(cost_text(estimate_cost(recipe.ingredients, prices)))
        with nutrition:
            st.subheader("Nutrition")
            if recipe.nutrition and recipe.nutrition_source and recipe.nutrition_basis:
                st.caption(f"{recipe.nutrition_basis} · Source {recipe.nutrition_source}")
                for key, value in recipe.nutrition.items():
                    if value is not None:
                        st.write(f"{key.replace('_', ' ').capitalize()} · {value}")
            else:
                st.write("Sourced nutrition unavailable")
