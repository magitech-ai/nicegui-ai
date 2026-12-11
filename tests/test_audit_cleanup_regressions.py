"""Regression tests for nicegui-ai stack audit cleanup items."""

from __future__ import annotations

from typing import Any

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.composer import MthComposer
from nicegui_ai.mth.inspector_drawer import MthBrowserPanel
from nicegui_ai.mth.plugins import MthUiPlugin
from nicegui_ai.mth.session_drawer import MthSessionDrawer
from nicegui_ai.mth.state import (
    MthAppState,
    MthAttachment,
    MthCapabilities,
    MthRecommendationItem,
    ToolExecutionStatus,
)


def test_preset_roster_is_state_only_without_a_composer_chip() -> None:
    """DSH seats the preset above the box, so the composer builds no preset
    button/menu; the host roster still drives agent_preset state."""
    with ui.column():
        composer = MthComposer(
            agent_preset="standard",
            agent_presets=[
                {"id": "standard", "name": "Standard"},
                {"id": "minimal", "name": "Minimal"},
            ],
        )
        assert composer.preset_btn is None
        assert composer.agent_presets[1]["id"] == "minimal"


def test_workspace_file_attachments_preserved_on_submit() -> None:
    """Workspace file attachments (empty data_b64) are forwarded, not dropped."""
    captured: list[tuple[str, list[dict[str, Any]]]] = []
    with ui.column():
        app = MthApp(
            on_send_with_attachments=lambda text, atts: captured.append((text, atts))
        )
        ws_att = MthAttachment(
            id="att-1",
            name="src/app.py",
            size_bytes=128,
            media_type="text/x-python",
            is_image=False,
            data_b64="",
        )
        img_att = MthAttachment(
            id="att-2",
            name="shot.png",
            size_bytes=4,
            media_type="image/png",
            is_image=True,
            data_b64="MTIzNA==",
        )
        app._handle_send_with_attachments("check these", [ws_att, img_att])

    assert len(captured) == 1
    text, atts = captured[0]
    assert text == "check these"
    assert len(atts) == 2
    assert atts[0] == {
        "path": "src/app.py",
        "mediaType": "text/x-python",
        "name": "src/app.py",
    }
    assert atts[1]["data"] == "MTIzNA=="


def test_apply_ui_event_reads_arguments_and_nested_is_error() -> None:
    """apply_ui_event reads harness 'arguments' and nested message['isError']."""
    with ui.column():
        app = MthApp()
        app.apply_ui_event(
            "tool-call",
            {"callId": "c-1", "name": "bash"},
            {"seq": 1, "payload": {"arguments": {"command": "ls -la"}}},
        )
        turn = app.state.get_active_turn()
        assert turn is not None
        assert turn.tool_calls[0].args == {"command": "ls -la"}

        app.apply_ui_event(
            "tool-result",
            {"callId": "c-1", "content": "boom"},
            {"seq": 2, "payload": {"message": {"isError": True}}},
        )
        assert turn.tool_calls[0].status == ToolExecutionStatus.FAILED


def test_fork_turn_forwards_turn_id_to_host() -> None:
    """_handle_fork_turn sends (session, turn) to the host, never a ghost copy (#32)."""
    forked: list[tuple[str, str | None]] = []
    with ui.column():
        app = MthApp(on_fork_session=lambda sid, tid: forked.append((sid, tid)))
        sess = app.state.create_session(title="Live")
        turn = app.state.add_turn("hello")
        app._handle_fork_turn(turn.turn_id)
        assert len(app.state.sessions) == 1
        # Session-drawer forks carry no turn id.
        app.session_drawer._handle_fork(sess.id)
    assert forked == [(sess.id, turn.turn_id), (sess.id, None)]


def test_fork_turn_without_host_is_honest(monkeypatch: Any) -> None:
    """Without a host callback, fork warns instead of creating a ghost session."""
    notices: list[str] = []
    monkeypatch.setattr(ui, "notify", lambda msg, **kwargs: notices.append(str(msg)))
    with ui.column():
        app = MthApp()
        sess = app.state.create_session(title="Live")
        turn = app.state.add_turn("hello")
        app._handle_fork_turn(turn.turn_id)
    assert notices == ["Turn fork requires a connected host"]
    assert len(app.state.sessions) == 1
    assert sess in app.state.sessions


def test_context_window_has_one_source_the_stats_payload() -> None:
    """Only session.stats assigns context_window; usage events never do (#31)."""
    with ui.column():
        app = MthApp()
        assert app.composer.context_meter.visible is False
        app.apply_ui_event(
            "usage",
            {
                "inputTokens": 60000,
                "outputTokens": 4000,
                "totalTokens": 64000,
                "contextWindow": 128000,
            },
            {"seq": 9, "payload": {}},
        )
        # Usage carries token counts only; the window stays unset.
        assert app.state.context_occupancy.used_tokens == 64000
        assert app.state.context_occupancy.context_window == 0
        assert app.composer.context_meter.visible is False

        # The stats payload is the single writer path and reveals the meter.
        app.stats_view.set_stats(
            {"summary": {"contextWindow": 128000, "contextTokens": 64000}}
        )
        assert app.state.context_occupancy.context_window == 128000
        assert app.state.context_occupancy.percent() == 50.0
        assert app.composer.context_meter.visible is True


def test_stats_payload_assigns_context_window() -> None:
    """Host stats contextWindow feeds the composer occupancy denominator (#31)."""
    with ui.column():
        app = MthApp()
        app.stats_view.set_stats(
            {"summary": {"contextWindow": 128000, "contextTokens": 32000}}
        )
        assert app.state.context_occupancy.context_window == 128000
        assert app.composer.context_occupancy is app.state.context_occupancy
        app.state.context_occupancy.used_tokens = 64000
        assert app.state.context_occupancy.percent() == 50.0

        # A malformed or absent window never clobbers a real host value.
        app.stats_view.set_stats({"summary": {"contextWindow": "n/a"}})
        assert app.state.context_occupancy.context_window == 128000


def test_recommendations_and_preset_change_callbacks() -> None:
    """Clicking a recommendation and staging a preset invoke host callbacks."""
    actions: list[str] = []
    presets: list[str] = []
    with ui.column():
        state = MthAppState()
        app = MthApp(
            state=state,
            on_recommendation_action=lambda rec: actions.append(rec.action),
            on_preset_change=lambda p: presets.append(p),
        )
        app._trigger_recommendation(
            MthRecommendationItem(
                id="r1", title="Enable plugin", reason="Helpful", action="plugins"
            )
        )
        app._handle_preset_change("minimal")
    assert actions == ["plugins"]
    assert presets == ["minimal"]
    assert state.agent_preset == "minimal"


def test_capabilities_default_false_and_browser_external_btn_gated() -> None:
    """Optional capabilities default to False; external_btn hidden when unsandboxed."""
    caps = MthCapabilities()
    assert caps.automations is False
    assert caps.terminal is False
    assert caps.jobs is False
    with ui.column():
        panel = MthBrowserPanel()
        panel.navigate("https://example.com")
        assert panel.external_btn.visible is True
        panel._toggle_sandbox()
        assert panel.sandboxed is False
        assert panel.external_btn.visible is False


def test_workspace_dialogs_use_host_callbacks() -> None:
    """Workspace chooser and session drawer dialog route listing/mkdir via host callbacks, not local Path I/O."""
    listed_paths: list[str] = []
    created_paths: list[str] = []
    with ui.column():
        app = MthApp(
            on_list_dir=lambda path: (
                listed_paths.append(path) or [{"name": "sub", "is_dir": True}]
            ),
            on_create_dir=lambda path: created_paths.append(path),
        )
        # Both dialogs must be wired to host callbacks (no local iterdir/mkdir/cwd/home).
        assert app.on_list_dir is not None
        assert app.on_create_dir is not None
        app._open_workspace_chooser()
        app.session_drawer._show_add_workspace_dialog()
    assert len(listed_paths) >= 2


def test_recommendation_fallback_routes_settings_and_nav() -> None:
    """Without on_recommendation_action, settings opens settings and other navigates."""
    navs: list[str] = []
    settings_opened: list[bool] = []
    with ui.column():
        app = MthApp(
            on_open_settings=lambda: settings_opened.append(True),
            on_navigate=lambda target: navs.append(target),
        )
        app._trigger_recommendation(
            MthRecommendationItem(id="1", title="No-op", reason="", action="")
        )
        app._trigger_recommendation(
            MthRecommendationItem(id="2", title="Config", reason="", action="settings")
        )
        app._trigger_recommendation(
            MthRecommendationItem(id="3", title="Plugins", reason="", action="plugins")
        )
    assert settings_opened == [True]
    assert navs == ["plugins"]


def test_session_drawer_plugin_nav_gated_by_capabilities() -> None:
    """Built-in plugin nav entries (plugins/automations/liveshare) are hidden
    unless the matching host capability is enabled, and reappear when enabled.

    Covers the unwired capability gate: previously these controls were always
    shown regardless of capabilities.
    """
    plugins = [
        MthUiPlugin("plugins", "Plugins", "extension", lambda *_: None),
        MthUiPlugin("automations", "Automation tasks", "schedule", lambda *_: None),
        MthUiPlugin("liveshare", "Liveshare", "share", lambda *_: None, "more"),
    ]
    with ui.column():
        drawer = MthSessionDrawer(
            sessions=[], ui_plugins=plugins, on_navigate=lambda _target: None
        )

        # Default capabilities: all optional chrome hidden.
        for pid in ("plugins", "automations", "liveshare"):
            assert pid not in drawer._nav_rows

        # Enable the capabilities; nav entries must be rebuilt and shown.
        drawer.set_capabilities(
            MthCapabilities(
                plugins=True,
                automations=True,
                liveshare=True,
                browser=True,
                terminal=True,
                jobs=True,
                github_forge=True,
                worktrees=True,
                timeline=True,
                inspector=True,
            )
        )
        for pid in ("plugins", "automations", "liveshare"):
            assert pid in drawer._nav_rows

        # Turning the capabilities off hides them again.
        drawer.set_capabilities(MthCapabilities())
        for pid in ("plugins", "automations", "liveshare"):
            assert pid not in drawer._nav_rows
