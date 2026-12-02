"""Tests for the global Coolicons Quasar icon mapper."""

import pytest
from nicegui import app

from nicegui_ai.mth.icons import (
    _INSTALL_MARKER,
    COOLICONS_SVG,
    MATERIAL_TO_COOLICONS,
    coolicon_map_script,
    coolicon_quasar_svg,
    coolicon_svg_html,
    install_coolicons,
    resolve_coolicon_name,
)


def test_alias_map_covers_material_names() -> None:
    for name in (
        "add",
        "arrow_back",
        "close",
        "refresh",
        "crop_square",
        "history",
        "notes",
        "remove",
        "scroll",
        "share",
        "sliders",
        "unfold_more",
    ):
        assert name in MATERIAL_TO_COOLICONS
    assert all(
        resolve_coolicon_name(name) in COOLICONS_SVG for name in MATERIAL_TO_COOLICONS
    )


def test_resolve_coolicon_name() -> None:
    assert resolve_coolicon_name("add") == "plus"
    assert resolve_coolicon_name("coolicons:plus") == "plus"
    assert resolve_coolicon_name("ci:plus") == "plus"
    assert resolve_coolicon_name("") is None
    assert resolve_coolicon_name("does-not-exist") is None


def test_coolicon_quasar_svg() -> None:
    svg = coolicon_quasar_svg("add")
    assert svg is not None
    assert "@@" in svg
    assert svg.endswith("|0 0 24 24")
    assert "fill:none;stroke:currentColor" in svg
    assert coolicon_quasar_svg("does-not-exist") is None


def test_coolicon_svg_html() -> None:
    html = coolicon_svg_html("add", size=24, css_class="mth-ink-accent")
    assert html.startswith('<svg class="mth-ink-accent"')
    assert 'width="24"' in html
    assert "<path" in html
    assert coolicon_svg_html("does-not-exist") == ""


def test_coolicon_map_script() -> None:
    script = coolicon_map_script()
    assert "vue_config.iconMapFn=__mthCooliconFn" in script
    assert '"add":"plus"' in script
    assert '"plus":"M6 12H18M12 6V18' in script


def test_install_coolicons_is_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    clean = "app.use(Quasar, {config: vue_config});"
    monkeypatch.setattr(app.config, "vue_config_script", clean)
    install_coolicons()
    installed = app.config.vue_config_script
    install_coolicons()
    assert app.config.vue_config_script == installed
    assert installed.count(f"// {_INSTALL_MARKER}") == 1
    assert installed.endswith(clean)
