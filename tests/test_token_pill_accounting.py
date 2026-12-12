"""Per-session token accounting regression.

Usage metrics used to accumulate process-wide (``+=`` per usage event), so
replaying a session's history on every load/switch kept inflating the pill
and every session showed the same global total. Metrics are now recomputed
from the active session's turns: replay is idempotent and totals are
per-session.
"""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.state import MthAppState, MthSession


def _app() -> MthApp:
    state = MthAppState(
        sessions=[
            MthSession(id="s1", title="One"),
            MthSession(id="s2", title="Two"),
        ]
    )
    state.active_session_id = "s1"
    with ui.column():
        return MthApp(state=state)


def _usage(app: MthApp, seq: int, input_tokens: int, output_tokens: int) -> None:
    app.apply_ui_event(
        "usage",
        {
            "inputTokens": input_tokens,
            "outputTokens": output_tokens,
            "totalTokens": input_tokens + output_tokens,
        },
        {"seq": seq, "type": "assistant/message", "payload": {}},
    )


def test_metrics_sum_active_session_turns() -> None:
    app = _app()
    app.state.add_turn("one")
    _usage(app, 1, 100, 10)
    app.state.add_turn("two")
    _usage(app, 2, 50, 5)
    metrics = app.state.metrics
    assert metrics.uncached_input_tokens == 150
    assert metrics.output_tokens == 15
    assert metrics.turns == 2
    assert metrics.total_tokens() == 165


def test_metrics_replay_is_idempotent() -> None:
    app = _app()
    app.state.add_turn("one")
    _usage(app, 1, 100, 10)
    _usage(app, 1, 100, 10)
    assert app.state.metrics.uncached_input_tokens == 100
    assert app.state.metrics.output_tokens == 10


def test_metrics_follow_active_session() -> None:
    app = _app()
    app.state.add_turn("one")
    _usage(app, 1, 100, 10)

    app._handle_session_select("s2")
    metrics = app.state.metrics
    assert metrics.uncached_input_tokens == 0
    assert metrics.output_tokens == 0
    assert metrics.turns == 0

    app.state.add_turn("other")
    _usage(app, 2, 7, 3)
    assert metrics.uncached_input_tokens == 7
    assert metrics.output_tokens == 3
