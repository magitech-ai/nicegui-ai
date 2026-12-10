"""Probes for the composer draft-change seam used by host draft persistence.

The composer reports TEXT-only draft changes (typing, quote insertion,
clear-on-accept) to the host, which persists them keyed per session.
Programmatic `set_text` (host restore) does not notify.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from nicegui import ui

from nicegui_ai.mth import MthApp, MthComposer


def _typed(composer: MthComposer, text: str) -> None:
    composer.input.set_value(text)
    composer._handle_input_change(SimpleNamespace(args=text))


def test_typing_notifies_draft_change() -> None:
    changes: list[str] = []
    composer = MthComposer(on_draft_change=changes.append)
    _typed(composer, "hello draft")
    _typed(composer, "hello draft!")
    assert changes == ["hello draft", "hello draft!"]


def test_accept_clears_draft_and_notifies_empty() -> None:
    changes: list[str] = []
    composer = MthComposer(
        on_send=lambda _t: None,
        on_draft_change=changes.append,
    )
    _typed(composer, "ship it")
    composer.submit()
    assert changes == ["ship it", ""]
    assert composer.get_text() == ""


def test_rejected_submit_keeps_draft_notification() -> None:
    changes: list[str] = []

    def _reject(_t: str) -> None:
        raise RuntimeError("nope")

    composer = MthComposer(on_send=_reject, on_draft_change=changes.append)
    _typed(composer, "keep me")
    with pytest.raises(RuntimeError, match="nope"):
        composer.submit()
    assert changes == ["keep me"]
    assert composer.get_text() == "keep me"


def test_insert_paths_notify_and_set_text_does_not() -> None:
    changes: list[str] = []
    composer = MthComposer(on_draft_change=changes.append)
    composer.insert_draft("spoken words")
    composer.insert_quote_draft("> quoted")
    assert changes == ["spoken words", "spoken words\n\n> quoted\n\n"]
    changes.clear()
    composer.set_text("host restored")
    assert changes == []


def test_no_callback_is_silent() -> None:
    composer = MthComposer(on_send=lambda _t: None)
    _typed(composer, "quiet")
    composer.submit()
    assert composer.get_text() == ""


def test_app_keys_draft_changes_by_active_session() -> None:
    changes: list[tuple[str, str]] = []

    def _capture(key: str, text: str) -> None:
        changes.append((key, text))

    with ui.column():
        app = MthApp(on_draft_change=_capture)
        app.state.active_session_id = "s-9"
        _typed(app.composer, "session draft")
        app.state.active_session_id = None
        _typed(app.composer, "hero draft")
    assert changes == [("s-9", "session draft"), ("new", "hero draft")]


def test_app_accept_clears_draft_for_active_session() -> None:
    from nicegui_ai.mth.state import MthSession

    changes: list[tuple[str, str]] = []
    with ui.column():
        app = MthApp(
            on_send_prompt=lambda _t: None,
            on_draft_change=lambda k, t: changes.append((k, t)),
        )
        app.state.sessions.append(MthSession(id="s-7", title="s-7"))
        app.state.active_session_id = "s-7"
        _typed(app.composer, "send me")
        app.composer.submit()
    assert changes == [("s-7", "send me"), ("s-7", "")]


def test_hero_draft_clears_origin_key_when_send_creates_session() -> None:
    changes: list[tuple[str, str]] = []
    with ui.column():
        app = MthApp(
            on_send_prompt=lambda _t: None,
            on_draft_change=lambda k, t: changes.append((k, t)),
        )
        assert app.state.active_session_id is None
        _typed(app.composer, "hero words")
        app.composer.submit()
    assert changes[0] == ("new", "hero words")
    assert changes[1] == (app.state.active_session_id, "")
    assert changes[2] == ("new", "")
