"""Regression probes for the turn/end reason shapes shown in the timeline.

Magimoire emits canonical turn/end reasons: ``{"kind": "error", "error":
{"message": ..., "code": ...}}`` for failures and ``{"kind": "aborted",
"reason": cause}`` for aborts; completed/blocked/max-tokens carry no
message. The timeline must surface the failure message instead of
swallowing it behind the generic "Turn ended with error" text.
"""

from __future__ import annotations

from typing import Any

from nicegui import ui

from nicegui_ai.mth import MthApp, MthAppState, MthSession


def _run_turn_end(reason: Any) -> tuple[list[str], list[str], int]:
    """Feed one turn/end reason, returning (captured errors, label texts, turns)."""
    captured: list[str] = []
    with ui.column():
        app = MthApp(state=MthAppState(sessions=[MthSession(id="s1", title="Main")]))
        original_add_error = app.timeline.add_error

        def capture(turn_id: str, message: str) -> None:
            captured.append(message)
            original_add_error(turn_id, message)

        app.timeline.add_error = capture  # type: ignore[method-assign]
        app.apply_ui_event(
            "turn-end",
            {"reason": reason},
            {"seq": 1, "type": "turn/end", "payload": {"reason": reason}},
        )
        labels = [
            str(element.text)
            for element in app.client.elements.values()
            if isinstance(element, ui.label) and getattr(element, "text", "")
        ]
        turns = app.state.metrics.turns
    return captured, labels, turns


def test_turn_end_error_message_reaches_timeline() -> None:
    """kind=error surfaces error.message (with code) instead of the generic text."""
    captured, labels, turns = _run_turn_end(
        {"kind": "error", "error": {"message": "boom", "code": "X"}}
    )
    assert captured == ["boom (X)"]
    assert any("boom" in label for label in labels)
    assert turns == 1


def test_turn_end_error_without_message_keeps_generic_fallback() -> None:
    """kind=error with no message falls back to the generic text (code kept)."""
    captured, _labels, _turns = _run_turn_end({"kind": "error", "error": {"code": "X"}})
    assert captured == ["Turn ended with error (X)"]

    captured, _labels, _turns = _run_turn_end({"kind": "error"})
    assert captured == ["Turn ended with error"]


def test_turn_end_aborted_with_textual_cause_shows_cause() -> None:
    """kind=aborted with a hook cause shows that cause text."""
    captured, _labels, _turns = _run_turn_end(
        {
            "kind": "aborted",
            "reason": {"kind": "hook", "reason": "deepseek-account/signed-out"},
        }
    )
    assert captured == ["Turn aborted: deepseek-account/signed-out"]

    captured, _labels, _turns = _run_turn_end(
        {"kind": "aborted", "reason": "stopped by user"}
    )
    assert captured == ["Turn aborted: stopped by user"]


def test_turn_end_aborted_without_textual_cause_is_silent() -> None:
    """Category-only abort causes (user/parent/disposed) render no error banner."""
    captured, _labels, turns = _run_turn_end(
        {"kind": "aborted", "reason": {"kind": "user"}}
    )
    assert captured == []
    assert turns == 1


def test_turn_end_completed_renders_no_error() -> None:
    """Non-error terminal kinds (completed/blocked) render no error banner."""
    for reason in ({"kind": "completed"}, {"kind": "blocked"}, {"kind": "max-tokens"}):
        captured, _labels, turns = _run_turn_end(reason)
        assert captured == []
        assert turns == 1
