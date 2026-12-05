"""Probe for host-derived recommendations in the NiceGUI session panel."""

from __future__ import annotations

from typing import Any

import pytest
from nicegui import ui

import nicegui_ai.mth.app as app_module
from nicegui_ai.mth import MthApp


def test_recommendations_snapshot_replaces_stale_rows() -> None:
    with ui.column():
        app = MthApp()
        app.update_recommendations(
            [
                {
                    "id": "stale",
                    "title": "Stale suggestion",
                    "reason": "Old state",
                    "action": "settings",
                }
            ]
        )
        assert [item.id for item in app.state.recommendations] == ["stale"]

        app.update_recommendations(
            [
                {
                    "id": "add-plugin",
                    "title": "Add a plugin",
                    "reason": "The plugin manager is mounted.",
                    "action": "plugins",
                },
                "ignored-not-a-dict",
            ]
        )
        items: list[dict[str, Any]] = [
            {
                "id": item.id,
                "title": item.title,
                "reason": item.reason,
                "action": item.action,
            }
            for item in app.state.recommendations
        ]
        assert items == [
            {
                "id": "add-plugin",
                "title": "Add a plugin",
                "reason": "The plugin manager is mounted.",
                "action": "plugins",
            }
        ]


def test_recommendations_render_in_the_session_panel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The panel itself displays host rows; state-only assertions are not enough."""
    rendered: list[str] = []
    original_label = app_module.ui.label

    def capture_label(text: object = "", *args: Any, **kwargs: Any) -> Any:
        rendered.append(str(text))
        return original_label(text, *args, **kwargs)

    monkeypatch.setattr(app_module.ui, "label", capture_label)
    with ui.column():
        app = MthApp()
        rendered.clear()
        app.update_recommendations(
            [
                {
                    "id": "stale",
                    "title": "Stale suggestion",
                    "reason": "Old state",
                    "action": "settings",
                }
            ]
        )
        assert "Recommendations" in rendered
        assert "Stale suggestion" in rendered
        assert "Old state" in rendered

        rendered.clear()
        app.update_recommendations(
            [
                {
                    "id": "add-plugin",
                    "title": "Add a plugin",
                    "reason": "The plugin manager is mounted.",
                    "action": "plugins",
                }
            ]
        )
        assert "Add a plugin" in rendered
        assert "The plugin manager is mounted." in rendered
        assert "Stale suggestion" not in rendered
