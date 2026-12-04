"""Deliverable coordinates and host-backed open-action probes."""

from __future__ import annotations

from typing import Any

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.state import MthDeliverableItem


def test_deliverable_carries_host_coordinates() -> None:
    item = MthDeliverableItem(
        file_path="report.md",
        description="Report",
        session_id="s-1",
        seq=7,
        index=2,
    )
    assert (item.session_id, item.seq, item.index) == ("s-1", 7, 2)
    # Defaults keep all existing call sites valid.
    bare = MthDeliverableItem(file_path="a.md")
    assert (bare.session_id, bare.seq, bare.index) == ("", 0, 0)


def test_host_open_callback_takes_precedence(monkeypatch: Any) -> None:
    opened: list[MthDeliverableItem] = []
    with ui.column():
        app = MthApp(
            on_open_deliverable_host=lambda item: opened.append(item),
        )
        item = MthDeliverableItem(
            file_path="report.md", session_id="s-1", seq=7, index=2
        )
        app._handle_open_deliverable(item)
        assert opened == [item]

        # Without a host callback the in-app diff preview remains the fallback.
        app.on_open_deliverable_host = None
        called: list[Any] = []
        monkeypatch.setattr(
            app.inspector_drawer, "show_diff", called.append, raising=False
        )
        app._handle_open_deliverable(item)
        assert called and called[0].file_path == "report.md"


def test_timeline_keeps_coordinates_on_the_turn() -> None:
    with ui.column():
        app = MthApp()
        turn = app.state.add_turn("request")
        app.timeline.render_turn(turn)
        item = MthDeliverableItem(file_path="x.md", session_id="s-1", seq=3, index=1)
        app.timeline.add_deliverable(turn.turn_id, item)
        assert item in turn.deliverables
        assert (item.session_id, item.seq, item.index) == ("s-1", 3, 1)
