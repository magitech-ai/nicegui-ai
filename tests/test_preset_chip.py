"""Agent preset chip probes for the MthApp/MthComposer surface."""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.composer import MthComposer


def test_preset_chip_uses_host_roster() -> None:
    with ui.column():
        composer = MthComposer(agent_presets=[])
        composer.set_agent_presets(
            [
                {"id": "standard", "name": "Standard"},
                {"id": "minimal", "name": "Minimal"},
            ],
            current="standard",
        )
        assert composer.agent_preset == "standard"
        composer._select_preset("minimal")
        assert composer.agent_preset == "minimal"


def test_app_preset_callback_and_state() -> None:
    seen: list[str] = []
    with ui.column():
        app = MthApp(on_preset_change=seen.append)
        app.set_agent_presets(
            [{"id": "standard", "name": "Standard"}], current="standard"
        )
        assert app.state.agent_preset == "standard"
        app._handle_preset_change("minimal")
        assert app.state.agent_preset == "minimal"
        assert seen == ["minimal"]
        app.on_preset_change = None
        app._handle_preset_change("standard")
        assert seen == ["minimal"]
