"""Probes for rich-text quotes: format, quote action, and quote-preview rendering."""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth import MthApp
from nicegui_ai.mth.composer import MthComposer
from nicegui_ai.mth.state import MthTurnItem
from nicegui_ai.mth.timeline import (
    MthAssistantBubble,
    MthTimeline,
    MthUserBubble,
    format_quote_text,
    split_quote_prefix,
)


def test_format_quote_text_matches_dsh() -> None:
    assert format_quote_text("one line") == "> one line"
    assert format_quote_text("a\r\nb\rc") == "> a\n> b\n> c"
    assert format_quote_text("a\n\nb") == "> a\n> \n> b"


def test_split_quote_prefix() -> None:
    assert split_quote_prefix("> quoted phrase\n\nUse that excerpt.") == (
        "quoted phrase",
        "Use that excerpt.",
    )
    assert split_quote_prefix("> only quote") == ("only quote", "")
    assert split_quote_prefix("plain text") == ("", "plain text")
    assert split_quote_prefix("> l1\n> l2\nrest") == ("l1\nl2", "rest")


def test_user_bubble_renders_quote_preview_and_rest() -> None:
    turn = MthTurnItem(
        turn_id="t1", user_text="> Durable source phrase\n\nUse that excerpt."
    )
    with ui.column():
        bubble = MthUserBubble(turn=turn)
    assert bubble.quote_text == "Durable source phrase"
    assert bubble.quote_label.text == "Durable source phrase"
    assert bubble._text_label.text == "Use that excerpt."


def test_user_bubble_long_quote_is_ellipsized_with_full_text_kept() -> None:
    quote = "\n".join(f"> Quote line {i}" for i in range(1, 82))
    turn = MthTurnItem(turn_id="t2", user_text=quote)
    with ui.column():
        bubble = MthUserBubble(turn=turn)
    assert bubble.quote_text.startswith("Quote line 1\n")
    assert bubble.quote_text.endswith("Quote line 81")
    assert bubble.quote_label.text.startswith("Quote line 1\n")
    assert bubble.quote_label.text.endswith("…")
    assert "Quote line 81" not in bubble.quote_label.text


def test_quote_actions_quote_whole_turns() -> None:
    captured: list[str] = []
    user_turn = MthTurnItem(turn_id="t3", user_text="prompt **text**")
    assistant_turn = MthTurnItem(
        turn_id="t4", user_text="q", assistant_text="Answer line\nsecond"
    )
    with ui.column():
        user_bubble = MthUserBubble(turn=user_turn, on_quote=captured.append)
        assistant_bubble = MthAssistantBubble(
            turn=assistant_turn, on_quote=captured.append
        )
    user_bubble._handle_quote()
    assistant_bubble._handle_quote()
    assert captured == ["> prompt **text**", "> Answer line\n> second"]


def test_timeline_wires_quote_action_to_callback() -> None:
    captured: list[str] = []
    with ui.column():
        timeline = MthTimeline(on_quote_turn=captured.append)
        timeline.render_turn(
            MthTurnItem(turn_id="t5", user_text="q", assistant_text="visible answer")
        )
        timeline._assistant_bubbles["t5"]._handle_quote()
    assert captured == ["> visible answer"]


def test_composer_insert_quote_draft_separates_with_blank_line() -> None:
    composer = MthComposer()
    composer.insert_quote_draft("> quoted")
    assert composer.input.value == "> quoted\n\n"
    composer.set_text("draft")
    composer.insert_quote_draft("> quoted")
    assert composer.input.value == "draft\n\n> quoted\n\n"
    composer.set_text("draft\n")
    composer.insert_quote_draft("> quoted")
    assert composer.input.value == "draft\n\n> quoted\n\n"
    composer.set_text("draft\n\n")
    composer.insert_quote_draft("> quoted")
    assert composer.input.value == "draft\n\n> quoted\n\n"


def test_app_quote_turn_inserts_into_composer() -> None:
    with ui.column():
        app = MthApp()
        app._handle_quote_turn("> quoted excerpt")
    assert app.composer.get_text() == "> quoted excerpt"
    assert app.composer.input.value == "> quoted excerpt\n\n"
