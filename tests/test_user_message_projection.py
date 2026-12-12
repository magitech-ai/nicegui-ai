"""User-message projection regression (the "(session stream)" placeholder).

Replayed sessions must render the real user prompt with its event time, live
optimistic echoes must not duplicate, and non-content events must not create
placeholder turns ahead of the prompt.
"""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.state import MthAppState, MthSession, iso_from_epoch

EPOCH = 1_797_000_000.0


def _make_app() -> MthApp:
    state = MthAppState(sessions=[MthSession(id="s1", title="Main")])
    with ui.column():
        return MthApp(state=state)


def _raw(seq: int, type_: str) -> dict:
    return {"seq": seq, "type": type_, "payload": {}, "time": EPOCH}


def test_replayed_user_message_creates_real_turn_with_event_time() -> None:
    app = _make_app()
    app.apply_ui_event("raw", {}, _raw(0, "permission/preset"))
    assert app.state.get_active_session().turns == []

    app.apply_ui_event(
        "user-message",
        {"text": "probe alpha", "time": EPOCH},
        _raw(9, "user/message"),
    )
    turns = app.state.get_active_session().turns
    assert [t.user_text for t in turns] == ["probe alpha"]
    assert turns[0].created_at == iso_from_epoch(EPOCH)


def test_live_echo_deduped_and_next_turn_created() -> None:
    app = _make_app()
    turn = app.state.add_turn("hi")
    turn.is_deliberating = True
    app.timeline.render_turn(turn)

    app.apply_ui_event(
        "user-message", {"text": "hi", "time": EPOCH}, _raw(1, "user/message")
    )
    assert len(app.state.get_active_session().turns) == 1

    turn.is_deliberating = False
    turn.assistant_text = "Hello!"
    app.apply_ui_event(
        "user-message", {"text": "hi again", "time": EPOCH}, _raw(2, "user/message")
    )
    assert [t.user_text for t in app.state.get_active_session().turns] == [
        "hi",
        "hi again",
    ]


def test_placeholder_turn_adopts_real_text() -> None:
    app = _make_app()
    app.apply_ui_event(
        "approval-request",
        {"requestId": "r1", "callId": "c1", "name": "bash"},
        _raw(1, "approval/asked"),
    )
    turn = app.state.get_active_turn()
    assert turn is not None and turn.user_text == "(session stream)"

    app.apply_ui_event(
        "user-message",
        {"text": "real prompt", "time": EPOCH},
        _raw(2, "user/message"),
    )
    assert turn.user_text == "real prompt"
    assert turn.created_at == iso_from_epoch(EPOCH)
    assert len(app.state.get_active_session().turns) == 1
