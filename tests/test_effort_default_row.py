"""Composer Effort menu parity: synthetic Default row (dsh model-selection).

The Effort submenu offers Default first (choosing it clears the explicit
effort so sends omit ``reasoningEffort``); the row label falls back to
"Default" when no effort is effective. Models declaring no efforts hide the
row entirely.
"""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth.composer import MthComposer, MthModelSelectDialog
from nicegui_ai.mth.state import MthModelOption

EFFORT_MODEL = MthModelOption(
    provider="p",
    id="m1",
    name="Model One",
    reasoning_efforts=("low", "medium", "high"),
)
PLAIN_MODEL = MthModelOption(provider="p", id="m2", name="Model Two")


def _label_texts(element: object) -> list[str]:
    return [
        str(descendant.text)
        for descendant in element.descendants()  # type: ignore[attr-defined]
        if descendant.__class__.__name__ in ("Label", "Button")
    ]


def test_effort_submenu_offers_default_and_clears_on_select() -> None:
    changes: list[tuple[str, str]] = []
    with ui.column():
        composer = MthComposer(
            current_model="m1",
            available_models=[EFFORT_MODEL],
            on_model_change=lambda m, e: changes.append((m, e)),
        )
        assert composer.reasoning_effort == "medium"
        labels = _label_texts(composer)
        assert "Effort" in labels
        assert "Default" in labels

        composer._handle_model_selected("m1", "")
        assert composer.reasoning_effort == ""
        assert changes == [("m1", "")]


def test_effort_row_hidden_when_model_declares_none() -> None:
    with ui.column():
        composer = MthComposer(
            current_model="m2",
            available_models=[PLAIN_MODEL],
        )
        assert composer.reasoning_effort == ""
        assert "Effort" not in _label_texts(composer)


def test_model_dialog_default_button_clears_effort() -> None:
    with ui.column():
        dialog = MthModelSelectDialog(
            current_model="m1",
            available_models=[EFFORT_MODEL],
            reasoning_effort="high",
        )
        assert "Default" in _label_texts(dialog)
        dialog._set_effort("")
        assert dialog.reasoning_effort == ""
        dialog._set_effort("bogus")
        assert dialog.reasoning_effort == ""
