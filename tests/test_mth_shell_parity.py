"""Executable probes for the Web/Desktop shell crosswalk row.

Pins the observable behaviour that row 163 claims for shell navigation,
Chat/Trajectory switching, theme toggling and session-panel toggling, plus the
ratified product-brand divergence: the product name is Magimoire while the
Spark mark and wordmark remain parent-brand assets.
"""

from __future__ import annotations

from typing import Any

import pytest
from nicegui import ui

import nicegui_ai.mth.app as app_module
from nicegui_ai.mth import MthApp, MthAppState, MthUiPlugin
from nicegui_ai.mth.brand import PRODUCT_NAME, spark_lockup_html


def test_shell_navigation_routes_inline_views_and_returns_to_chat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sidebar nav opens a plugin surface; the rendered Back to Chat button returns."""
    rendered: list[str] = []
    back_buttons: list[Any] = []
    original_button = app_module.ui.button

    def capture_button(text: object = "", *args: Any, **kwargs: Any) -> Any:
        button = original_button(text, *args, **kwargs)
        if str(text) == "Back to Chat":
            back_buttons.append(button)
        return button

    monkeypatch.setattr(app_module.ui, "button", capture_button)
    with ui.column():
        app = MthApp()
        app.ui_plugins.register(
            MthUiPlugin(
                "probe-page",
                "Probe page",
                "widgets",
                lambda a, _c: rendered.append(a.shell_view),
            )
        )

        app._handle_navigate("probe-page")
        assert app.shell_view == "probe-page"
        assert rendered == ["probe-page"]
        assert app.conversation_body.visible is False
        assert "hidden" not in app.inline_view_container.classes

        # Exercise the actual on_click callback rendered at app.py:978, not the
        # underlying set_shell_view call, so a no-op button cannot pass.
        assert len(back_buttons) == 1
        click_handlers = [
            listener.handler
            for listener in back_buttons[0]._event_listeners.values()
            if listener.type == "click"
        ]
        assert len(click_handlers) == 1
        click_handlers[0](None)
        assert app.shell_view == "conversation"
        assert app.conversation_body.visible is True
        assert "hidden" in app.inline_view_container.classes

        app._handle_navigate("does-not-exist")
        assert app.shell_view == "conversation"


def test_chat_trajectory_tabs_switch_state_visibility_and_tab_classes() -> None:
    """Chat and Trajectory are mutually exclusive, with the active tab marked."""
    with ui.column():
        app = MthApp()

        app.set_active_view("trajectory")
        assert app.state.active_view == "trajectory"
        assert app.timeline.visible is False
        assert app.trajectory_view.visible is True
        assert "mth-tab-active" in app.trajectory_tab_btn.classes
        assert "mth-tab-idle" in app.chat_tab_btn.classes

        app.set_active_view("chat")
        assert app.state.active_view == "chat"
        assert app.timeline.visible is True
        assert app.trajectory_view.visible is False

        app.set_active_view("trajectory")
        app.apply_settings(coding_tools=False)
        assert app.state.active_view == "chat"


def test_theme_toggle_round_trips_and_reaches_the_theme_seam(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """toggle_theme cycles system -> dark -> light -> dark and applies every mode."""
    applied: list[str] = []
    monkeypatch.setattr(app_module, "apply_theme_mode", applied.append)
    state = MthAppState()
    state.theme_mode = "system"
    with ui.column():
        app = MthApp(state=state)
        assert app.toggle_theme() == "dark"
        assert app.toggle_theme() == "light"
        assert app.toggle_theme() == "dark"
        assert app.state.theme_mode == "dark"
    assert applied == ["dark", "light", "dark"]


def test_session_panel_and_sidebar_toggles_update_state_and_visibility() -> None:
    """Panel toggles are round-trip state changes, not one-way local flags."""
    with ui.column():
        app = MthApp(state=MthAppState())

        assert app.state.session_panel_open is False
        app.toggle_session_panel()
        assert app.state.session_panel_open is True
        assert app.session_panel.visible is True
        app.toggle_session_panel()
        assert app.state.session_panel_open is False
        assert app.session_panel.visible is False

        assert app.state.sidebar_collapsed is False
        app.toggle_sidebar()
        assert app.state.sidebar_collapsed is True
        assert app.session_drawer.collapsed is True
        # Collapse mounts the rail with the settle fade, not an instant swap.
        assert any(
            "mp-drawer-rail-in" in child.classes
            for child in app.session_drawer.default_slot.children
        )
        app.toggle_sidebar()
        assert app.state.sidebar_collapsed is False
        assert any(
            "mp-drawer-wide-in" in child.classes
            for child in app.session_drawer.default_slot.children
        )

        assert app.state.inspector_open is False
        app.toggle_inspector()
        assert app.state.inspector_open is True
        assert app.inspector_drawer.visible is True
        app.toggle_inspector()
        assert app.state.inspector_open is False
        assert app.inspector_drawer.visible is False


def test_product_branding_is_endorsed_and_explicit() -> None:
    """The product name is user-facing; Spark stays the parent-brand mark."""
    assert PRODUCT_NAME == "Magimoire"
    assert "MAGITECH" in spark_lockup_html()
    with ui.column():
        app = MthApp()
        assert app.title_label.text == f"{PRODUCT_NAME} Session"
