"""Probes for submission echo: the composer keeps its draft until the host accepts.

DSH keeps a submitted text-plus-image draft in the read-only composer behind a
busy send control until the host accepts the prompt; only then does the
composer clear and the conversation show the message once.
"""

from __future__ import annotations

from typing import Any

import pytest
from nicegui import ui

from nicegui_ai.mth import MthApp, MthComposer


def test_pending_until_dispatch_accepted() -> None:
    during: dict[str, Any] = {}
    composer = MthComposer(
        on_send_with_attachments=lambda text, atts: during.update(
            text=composer.get_text(),
            attachments=len(composer.attachments),
            enabled=composer.input.enabled,
            pending=composer.pending_submission is not None,
            sent=(text, len(atts)),
        )
    )
    composer.add_attachment(name="echoed.png", size_bytes=4, is_image=True)
    composer.set_text("回显这条消息")
    composer.submit()
    assert during == {
        "text": "回显这条消息",
        "attachments": 1,
        "enabled": False,
        "pending": True,
        "sent": ("回显这条消息", 1),
    }
    assert composer.get_text() == ""
    assert composer.attachments == []
    assert len(composer.last_submitted_attachments) == 1
    assert composer.pending_submission is None
    assert composer.input.enabled


def test_dispatch_failure_restores_draft() -> None:
    def _reject(_text: str, _atts: Any) -> None:
        raise RuntimeError("host refused the prompt")

    composer = MthComposer(on_send_with_attachments=_reject)
    att = composer.add_attachment(name="echoed.png", size_bytes=4, is_image=True)
    composer.set_text("keep this draft")
    with pytest.raises(RuntimeError, match="host refused"):
        composer.submit()
    assert composer.get_text() == "keep this draft"
    assert composer.attachments == [att]
    assert composer.last_submitted_attachments == []
    assert composer.pending_submission is None
    assert composer.input.enabled


def test_double_submit_while_pending_is_ignored() -> None:
    calls: list[str] = []
    composer = MthComposer(
        on_send_with_attachments=lambda text, _atts: (
            calls.append(text),
            composer.submit(),
        )
    )
    composer.set_text("once only")
    composer.submit()
    assert calls == ["once only"]
    assert composer.get_text() == ""


def test_queue_acceptance_clears_after_callback() -> None:
    during: dict[str, Any] = {}
    composer = MthComposer(
        on_send_with_attachments=lambda *_a: pytest.fail("must queue, not send"),
        on_queue_message=lambda _msg: during.update(text=composer.get_text()),
    )
    composer.set_running(True)
    composer.set_busy_send_mode("queue")
    composer.set_text("queued draft")
    composer.submit()
    assert during == {"text": "queued draft"}
    assert composer.get_text() == ""
    assert len(composer.queued_messages) == 1
    assert composer.pending_submission is None


def test_restore_pending_submission_keeps_draft() -> None:
    composer = MthComposer(
        on_send_with_attachments=lambda *_a: composer.restore_pending_submission()
    )
    composer.set_text("host rejected asynchronously")
    composer.submit()
    assert composer.get_text() == "host rejected asynchronously"
    assert composer.last_submitted_attachments == []
    assert composer.pending_submission is None
    assert composer.input.enabled


def test_app_defers_turn_render_until_host_accepts() -> None:
    during: dict[str, Any] = {}
    with ui.column():
        app = MthApp(
            on_send_with_attachments=lambda text, atts: during.update(
                turns=len(app.state.sessions[0].turns) if app.state.sessions else 0,
                text=text,
            )
        )
        app.composer.set_text("deferred turn")
        app.composer.submit()
    assert during == {"turns": 0, "text": "deferred turn"}
    assert app.state.sessions[0].turns[-1].user_text == "deferred turn"
