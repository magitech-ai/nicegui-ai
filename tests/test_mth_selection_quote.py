"""Probes for the selection-span quote trigger on conversation turns.

Selecting text inside a turn reveals a floating Quote button; activating it
inserts the DSH-format blockquote of the selected span into the composer.
"""

from __future__ import annotations

from types import SimpleNamespace

from nicegui import ui

from nicegui_ai.mth.state import MthTurnItem
from nicegui_ai.mth.timeline import (
    MthAssistantBubble,
    MthTimeline,
    MthUserBubble,
)


def _selected(bubble: object, text: object) -> None:
    bubble._handle_selection_change(SimpleNamespace(args=text))  # type: ignore[attr-defined]


def test_user_bubble_selection_quote_flow() -> None:
    captured: list[str] = []
    turn = MthTurnItem(turn_id="u1", user_text="prompt with several words")
    with ui.column():
        bubble = MthUserBubble(turn=turn, on_quote=captured.append)
    assert bubble.selection_quote_btn.visible is False

    _selected(bubble, "several words")
    assert bubble.selection_quote_btn.visible is True
    bubble._handle_selection_quote()
    assert captured == ["> several words"]
    assert bubble.selection_quote_btn.visible is False


def test_assistant_bubble_selection_quote_flow() -> None:
    captured: list[str] = []
    turn = MthTurnItem(
        turn_id="a1", user_text="q", assistant_text="answer with a span\nsecond line"
    )
    with ui.column():
        bubble = MthAssistantBubble(turn=turn, on_quote=captured.append)
    assert bubble.selection_quote_btn.visible is False

    _selected(bubble, "a span\nsecond")
    assert bubble.selection_quote_btn.visible is True
    bubble._handle_selection_quote()
    assert captured == ["> a span\n> second"]
    assert bubble.selection_quote_btn.visible is False


def test_empty_selection_stays_hidden_and_click_is_noop() -> None:
    captured: list[str] = []
    turn = MthTurnItem(turn_id="u2", user_text="prompt")
    with ui.column():
        bubble = MthUserBubble(turn=turn, on_quote=captured.append)
    for args in ("", "   ", None, 42):
        _selected(bubble, args)
        assert bubble.selection_quote_btn.visible is False
    bubble._handle_selection_quote()
    assert captured == []

    _selected(bubble, "prompt")
    assert bubble.selection_quote_btn.visible is True
    _selected(bubble, "")
    assert bubble.selection_quote_btn.visible is False
    bubble._handle_selection_quote()
    assert captured == []


def test_selection_handler_registered_on_bubble_root() -> None:
    turn = MthTurnItem(turn_id="u3", user_text="prompt")
    with ui.column():
        bubble = MthUserBubble(turn=turn, on_quote=lambda _t: None)
    listener_types = {
        listener.type for listener in getattr(bubble, "_event_listeners", {}).values()
    }
    assert "pointerup" in listener_types


def test_no_quote_callback_no_selection_button_or_listener() -> None:
    turn = MthTurnItem(turn_id="u4", user_text="prompt")
    with ui.column():
        bubble = MthUserBubble(turn=turn)
    assert not hasattr(bubble, "selection_quote_btn")


def test_timeline_selection_quote_reaches_callback() -> None:
    captured: list[str] = []
    with ui.column():
        timeline = MthTimeline(on_quote_turn=captured.append)
        timeline.render_turn(
            MthTurnItem(
                turn_id="t9", user_text="q", assistant_text="visible answer span"
            )
        )
        bubble = timeline._assistant_bubbles["t9"]
        _selected(bubble, "visible answer")
        bubble._handle_selection_quote()
    assert captured == ["> visible answer"]
