"""Probes for host-driven subagent and agent-team panel state."""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth import MthApp


def test_teamwork_toggle_reaches_the_injected_callback() -> None:
    toggles: list[bool] = []
    with ui.column():
        app = MthApp(on_teamwork_toggle=toggles.append)
        app.composer._set_teamwork(True)
        app.composer._set_teamwork(False)
    assert toggles == [True, False]


def test_host_snapshots_replace_panel_rows() -> None:
    with ui.column():
        app = MthApp()
        app.update_subagents(
            [
                {"id": "sub-1", "name": "Researcher", "status": "running"},
                "not-a-dict",
            ]
        )
        assert [row.session_id for row in app.state.subagents] == ["sub-1"]
        assert app.state.subagents[0].title == "Researcher"

        app.update_shared_tasks(
            [
                {
                    "id": "t-1",
                    "subject": "Audit UI",
                    "status": "in_progress",
                    "owner": "reviewer",
                    "description": "Check diffs",
                }
            ]
        )
        assert app.state.shared_tasks[0].task_id == "t-1"
        assert app.state.shared_tasks[0].owner == "reviewer"
