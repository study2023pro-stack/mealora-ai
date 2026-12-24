"""Local V6 branding and Streamlit presentation assets."""

from base64 import b64encode
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parents[2] / "assets"
LOGO = (ASSETS / "icons" / "mealora.svg").read_text(encoding="utf-8").strip()
LOGO_URL = "data:image/svg+xml;base64," + b64encode(LOGO.encode()).decode()
WORDMARK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 226 50">'
    + LOGO.replace("<svg ", '<svg width="43" height="43" x="0" y="3" ', 1)
    + '<text x="54" y="33" fill="#fff" font-family="Arial,sans-serif" '
    'font-size="24" font-weight="700" letter-spacing="-.7">Mealora AI</text></svg>'
)


def apply_theme() -> None:
    st.set_page_config(page_title="Mealora AI", page_icon=LOGO_URL, layout="wide",
                       initial_sidebar_state="auto", menu_items={"About": "Mealora AI · v0.6.0"})
    st.logo(WORDMARK, icon_image=LOGO, size="large")
    st.html(ASSETS / "styles" / "mealora.css")
