"""Tests for DSH-parity upgrades in nicegui_ai.mth."""

from __future__ import annotations

import pytest
from animas import Context
from nicegui import ui

from nicegui_ai.mth import (
    FAVICON_SVG,
    MAGITECH_WORDMARK_SVG,
    SPARK_MARK_SVG,
    MthApp,
    MthAppState,
    MthDeliverableItem,
    MthDiffItem,
    MthDiffPreview,
    MthFileTree,
    MthGoalState,
    MthJobItem,
    MthJobsPanel,
    MthPluginCatalogPanel,
    MthQueuedMessage,
    MthSession,
    MthSessionPanel,
    MthSharedTaskItem,
    MthSubagentItem,
    MthToolCallItem,
    MthTrajectoryEntry,
    MthTrajectoryView,
    MthUiBundle,
    MthUiBundleService,
    MthUiPlugin,
    MthUiPluginRegistry,
    ToolExecutionStatus,
    apply_font_sizes,
    apply_mth_ui_bundles,
    apply_theme_mode,
    favicon_data_url,
    setup_mth_theme,
    spark_lockup_html,
    spark_mark_html,
)


def test_theme_modes_and_font_sizes() -> None:
    """Exercise light, dark, system themes and font-size clamping."""
    with ui.column():
        setup_mth_theme("dark")
        apply_theme_mode("light")
        apply_theme_mode("system")
        apply_theme_mode("unknown")
        apply_font_sizes(14, 12, 13)
        apply_font_sizes(4, 99, 100)


def test_light_palette_keys_off_html_attribute_not_quasar_default_class() -> None:
    """First paint must not depend on post-load JS toggling body classes.

    Quasar/NiceGUI server-renders ``body--light`` by default, so keying the
    light palette off ``body.body--light`` made every page paint light until
    the websocket-delivered ``run_javascript`` flipped it to dark — the root
    shell (heavy page, slow socket) stayed light while /plugins went dark.
    """
    from nicegui_ai.mth.theme import MTH_THEME_CSS

    light_block = MTH_THEME_CSS.split("/* Explicit Light Theme Override")[1].split("}")[
        0
    ]
    assert 'html[data-ds-dark-theme="false"]' in light_block
    assert "body.body--light" not in light_block


def test_first_paint_theme_script_per_mode() -> None:
    """setup_mth_theme must inject a blocking head script applying the mode
    to <html> before <body> exists, per mode (dark/light/system)."""
    from nicegui_ai.mth.theme import _first_paint_theme_script

    dark = _first_paint_theme_script("dark")
    assert dark.startswith("<script>")
    assert "document.documentElement" in dark
    assert "data-ds-dark-theme" in dark
    assert "var d=true" in dark

    light = _first_paint_theme_script("light")
    assert "var d=false" in light

    system = _first_paint_theme_script("system")
    assert "prefers-color-scheme: dark" in system

    unknown = _first_paint_theme_script("unknown")
    assert "var d=true" in unknown


def test_diff_preview_renders_lines_wrap_and_markdown() -> None:
    """Verify MthDiffPreview renders unified diff lines, wrap toggle, and Markdown preview."""
    with ui.column():
        empty = MthDiffPreview(None)
        assert empty.diff_item is None

        diff = MthDiffItem(
            file_path="README.md",
            new_content="# Heading\nBody",
            diff_text="@@ -1 +1 @@\n-old\n+new\n context",
            added_lines=1,
            removed_lines=1,
        )
        preview = MthDiffPreview(diff)
        preview._toggle_wrap()
        assert preview.wrap_lines is True
        preview._toggle_markdown()
        assert preview.render_markdown is True
        preview._copy_diff()


def test_file_tree_search_and_dotfiles() -> None:
    """Exercise host-backed MthFileTree dotfile toggle and search filtering."""
    listed: list[str] = []
    with ui.column():
        tree = MthFileTree(workspace_root="/ws", on_list_dir=listed.append)
        tree.set_entries(
            "/ws",
            [
                {"name": ".env", "type": "file"},
                {"name": "app.py", "type": "file"},
                {"name": "sub", "type": "directory"},
            ],
        )
        tree.set_entries("/ws/sub", [{"name": "mod.py", "type": "file"}])
        tree._toggle_dotfiles()
        assert tree.show_dotfiles is True
        tree.search_input.set_value("mod")
        tree._handle_search(None)

        selected: list[str] = []
        tree.on_file_select = selected.append
        tree._handle_click("/ws/sub/mod.py")
        assert selected == ["/ws/sub/mod.py"]


def test_jobs_panel_two_press_stop() -> None:
    """Exercise MthJobsPanel two-press Stop -> Confirm stop and refresh."""
    killed: list[str] = []
    refreshed: list[bool] = []
    job = MthJobItem(
        job_id="j1", command="pytest", status="running", elapsed_s=2.0, output="ok"
    )

    with ui.column():
        panel = MthJobsPanel(
            jobs=[job],
            on_kill_job=killed.append,
            on_refresh=lambda: refreshed.append(True),
        )
        # First click arms confirmation
        panel._handle_stop_click("j1")
        assert killed == []
        # Second click executes kill
        panel._handle_stop_click("j1")
        assert killed == ["j1"]
        panel._handle_refresh()
        assert refreshed == [True]
        panel.set_jobs([])
        assert panel.jobs == []


def test_trajectory_view_and_session_panel() -> None:
    """Exercise MthTrajectoryView search and MthSessionPanel sections."""
    state = MthAppState()
    state.subagents = [
        MthSubagentItem(
            session_id="sub-1", title="Researcher", status="running", duration_s=5.0
        )
    ]
    state.shared_tasks = [
        MthSharedTaskItem(task_id="t1", title="Audit UI", status="in_progress")
    ]
    state.jobs = [MthJobItem(job_id="j1", command="ruff check", status="running")]

    killed: list[str] = []
    closed: list[bool] = []
    with ui.column():
        tv = MthTrajectoryView()
        tv.add_entry(
            MthTrajectoryEntry(
                seq=1, kind="tool-call", title="bash", payload={"cmd": "ls"}
            )
        )
        tv.search_input.set_value("bash")
        tv._on_search(None)
        tv.search_input.set_value("nonexistent")
        tv._on_search(None)
        tv.set_entries([])

        sp = MthSessionPanel(
            state, on_close=lambda: closed.append(True), on_kill_job=killed.append
        )
        sp.refresh()
        sp._handle_close()
        assert closed == [True]


def test_mth_app_events_settings_docks_and_views() -> None:
    """Exercise MthApp apply_ui_event, apply_settings, Chat|Trajectory tabs, and composer docks."""
    nav_targets: list[str] = []
    state = MthAppState(sessions=[MthSession(id="s1", title="Main", unread=True)])

    with ui.column():
        app = MthApp(
            state=state,
            on_navigate=nav_targets.append,
            on_open_settings=lambda: None,
            on_open_shortcuts=lambda: None,
        )
        # Apply live settings
        app.apply_settings(
            theme_mode="light",
            text_font_size=15,
            code_font_size=13,
            terminal_font_size=14,
            work_details_mode="detailed",
            busy_send_mode="steer",
            performance_mode="compact",
            coding_tools=True,
        )
        app.set_active_view("trajectory")
        assert app.state.active_view == "trajectory"
        app.apply_settings(coding_tools=False)
        assert app.state.active_view == "chat"

        # Empty session centers hero + composer; sending a turn anchors composer at bottom
        assert app.timeline._is_centered_empty is True
        assert "justify-center" in app.conversation_body.classes

        # Toggle Session Panel
        app.toggle_session_panel()
        assert app.state.session_panel_open is True

        # Ingest live UI events (text, reasoning, tool_call, todo_write, tool_result, turn-end)
        app.apply_ui_event(
            "reasoning-delta",
            {"delta": "thinking..."},
            {"seq": 1, "type": "assistant/message", "payload": {}},
        )
        assert app.timeline._is_centered_empty is False
        assert "justify-between" in app.conversation_body.classes
        app.apply_ui_event(
            "tool-call",
            {"callId": "c1", "name": "todo_write"},
            {
                "seq": 2,
                "type": "tool/call",
                "payload": {
                    "arguments": {
                        "todos": [
                            {"id": "1", "content": "Ship UI", "status": "in_progress"}
                        ]
                    }
                },
            },
        )
        assert len(app.state.todos) == 1
        app.apply_ui_event(
            "tool-result",
            {"callId": "c1", "content": "ok"},
            {"seq": 3, "type": "tool/result", "payload": {}},
        )
        app.apply_ui_event(
            "text-delta",
            {"delta": "All done!"},
            {"seq": 4, "type": "assistant/message", "payload": {}},
        )
        app.apply_ui_event(
            "turn-end",
            {"reason": "stop"},
            {"seq": 5, "type": "turn/end", "payload": {"reason": "stop"}},
        )
        assert app.state.metrics.turns == 1

        # Composer docks (Goal, Queue, Approval)
        app.composer.set_goal(
            MthGoalState(objective="Reach parity", active=True, round_count=2),
            on_toggle_pause=lambda: None,
            on_clear=lambda: None,
        )
        app.composer.set_queued_messages(
            [MthQueuedMessage(id="q1", text="follow up")], on_remove=lambda _: None
        )
        panel = app.composer.show_approval("c2", "bash", command_detail="rm -rf /tmp/x")
        panel.allow()
        app.composer.clear_approval()

        # Deliverables & Jobs & Session switching
        app._handle_open_deliverable(
            MthDeliverableItem(
                file_path="a.py", added_lines=2, removed_lines=1, diff_text="+x"
            )
        )
        app.update_jobs([MthJobItem(job_id="j9", command="echo 1", status="completed")])
        app.sync_sessions()
        app.session_drawer._handle_navigate("plugins")
        assert nav_targets == ["plugins"]

        # Timeline live tool resolution failure branch
        turn = app.state.get_active_turn()
        assert turn is not None
        t2 = MthToolCallItem(call_id="c-fail", name="bash", args={"command": "false"})
        app.timeline.add_tool_call(turn.turn_id, t2)
        app.timeline.resolve_tool_call("c-fail", "boom", ToolExecutionStatus.FAILED)

        # Inline shell view switching + error event rendering
        rendered_inline: list[str] = []
        app.set_shell_view(
            "plugins",
            lambda _box: rendered_inline.append("plugins"),
        )
        assert app.shell_view == "plugins"
        assert rendered_inline == ["plugins"]
        app.set_shell_view("conversation")
        assert app.shell_view == "conversation"

        app.apply_ui_event(
            "turn-end",
            {
                "reason": {
                    "kind": "error",
                    "error": {"message": "Quota exceeded", "code": "QUOTA"},
                }
            },
            {"seq": 6, "type": "turn/end", "payload": {"reason": {"kind": "error"}}},
        )
        app.apply_ui_event(
            "error",
            {"message": "401 Unauthorized"},
            {
                "seq": 7,
                "type": "turn/error",
                "payload": {"message": "401 Unauthorized"},
            },
        )

        # Trajectory swimlane filter chips & composer autocomplete sources
        app.trajectory_view.add_entry(
            MthTrajectoryEntry(seq=7, kind="user-input", title="prompt", payload={})
        )
        app.trajectory_view._set_filter("turns")
        app.trajectory_view._set_filter("calls")
        app.trajectory_view._set_filter("subcalls")
        app.trajectory_view._set_filter("all")

        app.composer.set_autocomplete_sources(
            files=["README.md", "pyproject.toml"],
            sessions=["Session 1"],
        )
        app.composer.set_placeholder("Ask anything")
        app.composer.input.set_value("@")
        app.composer._handle_input_change(None)
        app.composer._insert_reference("README.md")
        app.composer._set_teamwork(True)
        assert app.composer.teamwork_enabled is True
        app.composer.show_plan_review(
            "Refactor",
            "Step 1",
            on_approve=lambda: None,
        )

        # Creating a fresh empty session restores the centered hero + composer stage
        app._handle_new_session("default")
        assert app.timeline._is_centered_empty is True
        assert "justify-center" in app.conversation_body.classes


def test_magitech_brand_svgs() -> None:
    """Verify bare Magitech Spark mark, pure-path wordmark, and favicon exports."""
    assert 'viewBox="0 0 128 128"' in SPARK_MARK_SVG
    assert "MAGITECH" in MAGITECH_WORDMARK_SVG
    assert "#0D0C0F" in FAVICON_SVG
    assert favicon_data_url().startswith("data:image/svg+xml,")
    assert 'width="32"' in spark_mark_html(size=32)
    assert "MAGITECH" in spark_lockup_html()


def test_plugin_owned_components() -> None:
    """Exercise the concrete plugin pages rather than only the registry shell."""
    with ui.column():
        catalog = MthPluginCatalogPanel(
            [MthUiPlugin("custom", "Custom", "widgets", lambda app, container: None)]
        )
        assert catalog.plugins[0].id == "custom"
        catalog.set_plugins([])
        assert catalog.plugins == []


def test_standalone_navigation_settings_and_shortcuts() -> None:
    """Exercise internal standalone navigation and dialog entry points."""
    with ui.column():
        app = MthApp()
        for pid, title, icon in (
            ("automations", "Automation tasks", "schedule"),
            ("liveshare", "Liveshare", "share"),
        ):
            app.ui_plugins.register(
                MthUiPlugin(pid, title, icon, lambda _app, _container: None)
            )

        app._handle_navigate("plugins")
        assert app.shell_view == "plugins"
        app._handle_navigate("automations")
        assert app.shell_view == "automations"
        app._handle_navigate("liveshare")
        assert app.shell_view == "liveshare"
        app._handle_navigate("conversation")
        assert app.shell_view == "conversation"

        app._open_settings_dialog()
        app._open_shortcuts_dialog()


def test_standalone_builtin_pages_do_not_offer_unbacked_actions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from nicegui_ai.mth import plugins

    labels: list[str] = []
    buttons: list[str] = []
    original_label = plugins.ui.label
    original_button = plugins.ui.button

    def capture_label(text: object = "", *args: object, **kwargs: object) -> object:
        labels.append(str(text))
        return original_label(text, *args, **kwargs)

    def capture_button(text: object = "", *args: object, **kwargs: object) -> object:
        buttons.append(str(text))
        return original_button(text, *args, **kwargs)

    with ui.column() as container:
        app = MthApp()
        monkeypatch.setattr(plugins.ui, "label", capture_label)
        monkeypatch.setattr(plugins.ui, "button", capture_button)
        plugin = app.ui_plugins.get("plugins")
        assert plugin is not None
        plugin.render(app, container)

        # Host-owned surfaces are no longer advertised as built-in dead stubs.
        assert app.ui_plugins.get("automations") is None
        assert app.ui_plugins.get("liveshare") is None

    assert "Available" in labels
    assert buttons == []


def test_mth_ui_plugin_registry_registers_and_renders_plugin() -> None:
    """Verify the UI plugin seam is live, rather than an unused abstraction."""
    registry = MthUiPluginRegistry()

    def render(app: MthApp, container: ui.column) -> None:
        del app
        del container

    plugin = MthUiPlugin(
        id="custom",
        title="Custom",
        icon="widgets",
        render=render,
    )
    registry.register(plugin)

    assert registry.get("custom") is plugin
    assert registry.navigation() == [plugin]
    registry.unregister("custom")
    assert registry.get("custom") is None


async def test_mth_ui_bundle_mounts_through_animas_and_unmounts() -> None:
    """Verify UI bundle lifecycle is backed by one Animas context."""
    ctx = Context()
    registry = MthUiPluginRegistry()

    def render(app: MthApp, container: ui.column) -> None:
        del app
        del container

    provider_plugin = MthUiPlugin("bundled", "Bundled", "widgets", render)
    provider_calls = 0

    def provider(
        ctx: Context, ui_registry: MthUiPluginRegistry
    ) -> tuple[MthUiPlugin, ...]:
        nonlocal provider_calls
        provider_calls += 1
        del ctx
        del ui_registry
        return (provider_plugin,)

    bundle = MthUiBundle(
        id="test-ui",
        title="Test UI",
        providers=(provider,),
    )
    service = apply_mth_ui_bundles(ctx, registry=registry, bundles=(bundle,))
    assert isinstance(service, MthUiBundleService)
    assert service.mount("test-ui")
    assert provider_calls == 1
    await ctx.flush()
    assert provider_calls == 1
    assert registry.get("bundled") is provider_plugin

    assert await service.unmount("test-ui") is True
    await ctx.flush()
    assert registry.get("bundled") is None


async def test_mth_ui_bundle_reconcile_mounts_and_unmounts_profiles() -> None:
    """Verify profile enablement reconciles the mounted UI bundle set."""
    ctx = Context()
    registry = MthUiPluginRegistry()

    def provider(
        ctx: Context, ui_registry: MthUiPluginRegistry
    ) -> tuple[MthUiPlugin, ...]:
        del ctx, ui_registry
        return (
            MthUiPlugin(
                "test-plugin",
                "Test",
                "widgets",
                lambda app, container: None,
            ),
        )

    bundle = MthUiBundle(
        id="test-ui",
        title="Test UI",
        providers=(provider,),
    )
    service = apply_mth_ui_bundles(ctx, registry=registry, bundles=(bundle,))

    assert await service.reconcile(("test-ui",)) == ("test-ui",)
    await ctx.flush()
    assert registry.get("test-plugin") is not None

    assert await service.reconcile(()) == ()
    await ctx.flush()
    assert registry.get("test-plugin") is None
