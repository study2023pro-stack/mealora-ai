"""Verify the portable project structure and runtime configuration."""

import tomllib
from importlib import import_module
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = (
    "src", "src.ai", "src.conversation", "src.recommendation",
    "src.planning", "src.ui", "src.utils",
)
DIRECTORIES = (
    "data/raw", "data/processed", "data/reference", "models/artifacts",
    "models/metadata", "notebooks", "assets/images", "assets/icons",
    "assets/styles", "tests/unit", "tests/integration", "scripts/setup",
    "scripts/data", "scripts/training", "evaluation/metrics",
    "evaluation/figures", "exports", "docs/architecture", "docs/academic",
    "docs/screenshots",
)
FILES = (
    "app.py", "AGENTS.md", "README.md", "PROJECT_STATE.md", "CHANGELOG.md",
    ".gitignore", ".gitattributes", ".streamlit/config.toml", "requirements.txt",
    "requirements-dev.txt", "docs/architecture/README.md",
    "docs/academic/REQUIREMENTS.md", "docs/architecture/DATA_PROVENANCE.md",
)


def test_portable_project_structure() -> None:
    missing_directories = [path for path in DIRECTORIES if not (ROOT / path).is_dir()]
    missing_files = [path for path in FILES if not (ROOT / path).is_file()]

    assert not missing_directories
    assert not missing_files


def test_streamlit_theme_and_telemetry_configuration() -> None:
    import streamlit as st

    with (ROOT / ".streamlit" / "config.toml").open("rb") as config_file:
        config = tomllib.load(config_file)

    expected_theme = {
        "base": "light",
        "primaryColor": "#245C3B",
        "secondaryBackgroundColor": "#FFFFFF",
        "orangeColor": "#E9A65B",
        "backgroundColor": "#F6F7F2",
        "textColor": "#202B24",
    }
    assert {key: config["theme"][key] for key in expected_theme} == expected_theme
    assert config["theme"]["sidebar"]["backgroundColor"] == "#245C3B"
    assert config["theme"]["sidebar"]["textColor"] == "#FFFFFF"
    assert config["browser"]["gatherUsageStats"] is False
    for option, value in expected_theme.items():
        assert st.get_option(f"theme.{option}") == value
    assert st.get_option("browser.gatherUsageStats") is False


@pytest.mark.parametrize("package_name", PACKAGES)
def test_project_package_imports(package_name: str) -> None:
    package = import_module(package_name)
    package_directory = ROOT.joinpath(*package_name.split("."))

    assert package.__file__ is not None
    assert Path(package.__file__).resolve() == package_directory / "__init__.py"
