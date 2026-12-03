"""Export slash-command probes for the composer/app wiring."""

from __future__ import annotations

from typing import Any

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.composer import MthComposer


def test_export_slash_command_calls_host() -> None:
    calls: list[str] = []
    with ui.column():
        composer = MthComposer(on_export=lambda: calls.append("export"))
        composer.input.value = "/export"
        composer.submit()
        assert calls == ["export"]
        assert composer.input.value == ""

        # Without a callback the command is still consumed, not sent as text.
        bare = MthComposer()
        bare.input.value = "/export"
        bare.submit()
        assert bare.input.value == ""


def test_app_export_callback(monkeypatch: Any) -> None:
    seen: list[str] = []
    with ui.column():
        app = MthApp(on_export_session=lambda: seen.append("export"))
        app._handle_export()
        assert seen == ["export"]
        app.on_export_session = None
        app._handle_export()  # safe no-op
        assert seen == ["export"]
