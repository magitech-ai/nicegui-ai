"""Tests for mth app module."""

from nicegui_ai.mth.app import MthApp, main, register_mth_routes
from nicegui_ai.mth.state import MthAppState


def test_mth_app_init_default():
    app = MthApp()
    assert app.state is not None


def test_mth_app_init_with_state():
    state = MthAppState()
    app = MthApp(state=state)
    assert app.state is state


def test_mth_app_toggle_sidebar():
    app = MthApp()
    app.toggle_sidebar()


def test_mth_app_toggle_inspector():
    app = MthApp()
    app.toggle_inspector()


def test_mth_app_handle_model_change():
    app = MthApp()
    app._handle_model_change("gemini-pro", "High")


def test_mth_app_handle_permission_change():
    app = MthApp()
    app._handle_permission_change("strict")


def test_mth_app_handle_plan_toggle():
    app = MthApp()
    app._handle_plan_toggle(True)
    app._handle_plan_toggle(False)


def test_mth_app_handle_profile_change():
    app = MthApp()
    app._handle_profile_change("default")


def test_mth_app_handle_session_select():
    app = MthApp()
    app._handle_session_select("s1")


def test_mth_app_handle_new_session():
    app = MthApp()
    app._handle_new_session(workspace="default")


def test_mth_app_handle_pin_rename_fork():
    app = MthApp()
    app._handle_pin_session("s1")
    app._handle_rename_session("s1", "New Title")
    app._handle_fork_session("s1")


def test_mth_app_handle_archive_delete():
    app = MthApp()
    app._handle_archive_session("s1")
    app._handle_delete_session("s1")


def test_mth_app_handle_file_select():
    app = MthApp()
    app._handle_file_select("/tmp/test.py")


def test_mth_app_handle_send_abort():
    app = MthApp()
    app._handle_send("hello world")
    app._handle_abort()


def test_mth_app_handle_fork_turn():
    app = MthApp()
    app._handle_fork_turn("turn-1")


def test_mth_app_handle_edit_prompt():
    app = MthApp()
    app._handle_edit_prompt("edited text")


def test_mth_app_status_label_and_ink():
    app = MthApp()
    assert app._status_label_and_ink(type("S", (), {"status": "idle"})()) == (
        "Idle",
        "mth-ink-muted",
    )
    assert app._status_label_and_ink(type("S", (), {"status": "running"})()) == (
        "Active",
        "mth-ink-accent",
    )
    assert app._status_label_and_ink(type("S", (), {"status": "failed"})()) == (
        "Error",
        "mth-ink-danger",
    )


def test_mth_app_sync_status_badge():
    app = MthApp()
    app._sync_status_badge()
    assert app.status_badge.text == ""


def test_mth_app_set_workspace_root():
    app = MthApp()
    app.set_workspace_root("/tmp/ws")
    assert app.state.workspace_root == "/tmp/ws"
    assert app.workspace_chooser.text == "/tmp/ws"


def test_mth_app_set_work_details_mode():
    app = MthApp()
    app.set_work_details_mode("detailed")
    assert app.state.work_details_mode == "detailed"
    assert app.mode_chooser.text == "Detailed"


def test_mth_app_open_workspace_chooser():
    app = MthApp()
    app._open_workspace_chooser()


def test_mth_app_open_mode_chooser():
    app = MthApp()
    app._open_mode_chooser()


def test_mth_app_rich_events_inspector_and_secret_masking():
    """Verify rich UI events (approval, question, plan, deliverable, usage), Changes/Browser tabs, and secret masking."""
    from nicegui_ai.mth.state import MthDiffItem, MthJobItem, MthTurnItem
    from nicegui_ai.mth.timeline import MthUserBubble, mask_secrets

    masked, found = mask_secrets("Use key sk-proj-abcdefghijklmnop12345 please")
    assert found is True
    assert "sk-proj-" in masked
    assert "abcdefghijklmnop12345" not in masked

    bubble = MthUserBubble(
        MthTurnItem(turn_id="t1", user_text="Token ghp_1234567890abcdefghij")
    )
    assert bubble._has_secrets is True
    bubble._toggle_reveal()
    assert bubble._revealed is True
    bubble._toggle_reveal()
    assert bubble._revealed is False

    decisions: list[tuple[str, str]] = []
    retries: list[str] = []
    app = MthApp(
        on_approval_decision=lambda cid, act: decisions.append((cid, act)),
        on_retry_turn=lambda tid: retries.append(tid),
    )
    app.apply_ui_event(
        "text-delta", {"delta": "Hi"}, {"seq": 1, "type": "assistant/message"}
    )
    app.apply_ui_event(
        "approval-request",
        {
            "callId": "c1",
            "name": "bash",
            "reason": "Run pytest",
            "digest": "sha256:abcdef1234567890",
        },
        {"seq": 2, "type": "approval/request"},
    )
    app.apply_ui_event(
        "user-question",
        {"questionId": "q1", "question": "Continue?", "options": ["Yes", "No"]},
        {"seq": 3, "type": "question/ask"},
    )
    app.apply_ui_event(
        "plan-review",
        {"title": "Refactor", "summary": "Step 1"},
        {"seq": 4, "type": "plan/review"},
    )
    app.apply_ui_event(
        "file-changed",
        {"path": "src/app.py", "added": 5, "removed": 1, "diff": "+new"},
        {"seq": 5, "type": "file/changed"},
    )
    app.apply_ui_event(
        "usage",
        {"inputTokens": 100, "outputTokens": 50, "totalTokens": 150},
        {"seq": 6, "type": "turn/usage"},
    )
    app.apply_ui_event("turn-end", {"reason": "stop"}, {"seq": 7, "type": "turn/end"})
    assert app.state.metrics.total_tokens() == 150

    # Header jobs popover & Inspector Changes + Browser tabs
    app.update_jobs(
        [MthJobItem(job_id="j1", command="pytest", status="running", elapsed_s=2.0)]
    )
    app.inspector_drawer.update_changes(
        [MthDiffItem(file_path="a.py", added_lines=2, removed_lines=1, diff_text="+x")]
    )
    app.inspector_drawer.set_tab("changes")
    app.inspector_drawer.set_tab("browser")
    # dsh normalizes a bare host to a trailing slash; the guard pins that.
    app.inspector_drawer.browser_panel.navigate("http://127.0.0.1:8080")
    assert app.inspector_drawer.browser_panel.current_url == "http://127.0.0.1:8080/"
    app.inspector_drawer.browser_panel.navigate("javascript:alert(1)")
    assert app.inspector_drawer.browser_panel.current_url == "http://127.0.0.1:8080/"
    assert app.inspector_drawer.browser_panel.error_message == (
        "Only http and https URLs can be previewed."
    )

    # Retry turn callback
    active = app.state.get_active_session()
    assert active and active.turns
    app._handle_retry_turn(active.turns[0].turn_id)
    assert retries == [active.turns[0].turn_id]


def test_register_mth_routes():
    register_mth_routes()


def test_main_is_callable():
    assert callable(main)
