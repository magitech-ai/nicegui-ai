"""Session-row hover actions must actually reveal on hover.

Regression: the actions container carried ``hidden group-hover:flex`` and
the plain hover utility loses the cascade to ``.hidden`` in the utilities
layer, so Pin/Rename/Fork/Archive/Delete were unreachable by mouse. The
reveal needs the important variant (``group-hover:flex!``).
"""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth.session_drawer import MthSessionRow
from nicegui_ai.mth.state import MthSession


def _classes(element: object) -> list[str]:
    classes = getattr(element, "_classes", None)
    if classes:
        return list(classes)
    props = getattr(element, "_props", {}) or {}
    return (props.get("class") or "").split()


def test_session_row_hover_actions_reveal_on_hover() -> None:
    with ui.column():
        row = MthSessionRow(
            MthSession(id="s1", title="Session One"),
            is_active=False,
            on_select=lambda _id: None,
        )
    actions = [
        element
        for element in row.descendants()
        if any(c.startswith("group-hover:flex") for c in _classes(element))
    ]
    assert actions, "session row should render a hover-revealed actions container"
    for element in actions:
        classes = _classes(element)
        assert "hidden" in classes
        assert "group-hover:flex!" in classes
