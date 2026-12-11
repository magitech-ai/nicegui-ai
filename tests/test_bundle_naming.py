"""Bundle and entry-point names after the D-043 rename (issue #34)."""

from __future__ import annotations

import tomllib
from pathlib import Path

from nicegui_ai.mth.plugins import UI_PLUGIN_ENTRY_POINT
from nicegui_ai.mth.ui_bundles import (
    UI_BUNDLE_ENTRY_POINT,
    builtin_mth_ui_bundles,
)


def test_bundle_id_and_entry_point_groups_use_magimoire_names() -> None:
    assert UI_PLUGIN_ENTRY_POINT == "nicegui_ai.ui_plugins"
    assert UI_BUNDLE_ENTRY_POINT == "nicegui_ai.ui_bundles"

    bundle = builtin_mth_ui_bundles()[0]
    assert bundle.id == "magimoire-base-ui"
    assert bundle.title == "Magimoire Base UI"


def test_distribution_declares_the_same_entry_point_groups() -> None:
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    groups = data["project"]["entry-points"]
    assert UI_PLUGIN_ENTRY_POINT in groups
    assert UI_BUNDLE_ENTRY_POINT in groups
    assert not any("mth.ui_" in group for group in groups)
