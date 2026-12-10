"""Preset-seat and More-menu seam probes (DSH parity follow-up).

Pins: the single above-composer dropdown is the host agent-preset seat
(hero/new-session only, roster-driven, staged via the preset callback);
the retired work-profile pill/state is gone entirely; composer placeholder
switches hero vs active copy; the header More menu carries Copy Session as
Markdown, Feedback and Open-in (host apps) wired to their callbacks.
"""

from __future__ import annotations

import contextlib

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.composer import ACTIVE_PLACEHOLDER, DEFAULT_PLACEHOLDER
from nicegui_ai.mth.state import MthAppState
from nicegui_ai.mth.timeline import MthTimeline

PRESETS = [
    {"id": "standard", "name": "Standard mode", "description": "Balanced work"},
    {"id": "minimal", "name": "Minimal mode", "description": "Lightweight"},
]


def _label_texts(element: object) -> list[str]:
    return [
        str(descendant.text)
        for descendant in element.descendants()  # type: ignore[attr-defined]
        if isinstance(descendant, ui.label)
    ]


def _menu_item_texts(element: object) -> list[str]:
    texts: list[str] = []
    for descendant in element.descendants():  # type: ignore[attr-defined]
        if isinstance(descendant, ui.menu_item):
            for child in descendant.descendants():
                text = getattr(child, "text", "")
                if text:
                    texts.append(str(text))
                    break
    return texts


def _find_menu_item(element: object, text: str) -> ui.menu_item:
    for descendant in element.descendants():  # type: ignore[attr-defined]
        if isinstance(descendant, ui.menu_item):
            # Own label only: an outer item (e.g. "Open in") contains the
            # nested submenu labels among its descendants.
            own = [
                str(getattr(child, "text", ""))
                for child in descendant.descendants()
                if getattr(child, "text", "")
            ]
            if own and own[0] == text:
                return descendant
    raise AssertionError(f"menu item {text!r} not found")


def _find_dialogs(app: MthApp) -> list[ui.dialog]:
    return [
        element
        for element in app.client.elements.values()
        if isinstance(element, ui.dialog)
    ]


def _click(element: object) -> None:
    for listener in element._event_listeners.values():  # type: ignore[attr-defined]
        if listener.type == "click":
            with contextlib.suppress(Exception):
                listener.handler(None)


def test_hero_preset_seat_shows_roster_and_stages_selection() -> None:
    """Seat label = current preset display name; picking stages via callback."""
    selected: list[str] = []
    with ui.column():
        timeline = MthTimeline(
            on_select_preset=selected.append,
            agent_presets=PRESETS,
            agent_preset="standard",
        )
        timeline.set_centered_empty_mode(True)
        assert "Standard mode" in _label_texts(timeline)
        timeline._select_preset("minimal")
    assert selected == ["minimal"]
    assert timeline.agent_preset == "minimal"
    assert "Minimal mode" in _label_texts(timeline)


def test_preset_seat_hidden_without_roster() -> None:
    """No host presets composed -> no seat pill (DSH roster-gated label)."""
    with ui.column():
        timeline = MthTimeline()
        timeline.set_centered_empty_mode(True)
    assert "Into the Unknown" in _label_texts(timeline)
    assert "Standard mode" not in _label_texts(timeline)
    tune_icons = [
        element
        for element in timeline.descendants()
        if isinstance(element, ui.icon) and element.name == "tune"
    ]
    assert tune_icons == []


def test_work_profile_concept_is_gone() -> None:
    """One preset concept only: no active_profile state, no profile select."""
    state = MthAppState()
    assert not hasattr(state, "active_profile")
    assert not hasattr(state, "profiles")
    with ui.column():
        app = MthApp()
    assert not hasattr(app, "profile_select")
    assert not hasattr(app, "on_profile_change")
    assert not hasattr(app.timeline, "active_profile")


def test_app_preset_roster_reaches_timeline_seat() -> None:
    seen: list[str] = []
    with ui.column():
        app = MthApp(on_preset_change=seen.append)
        app.set_agent_presets(PRESETS, current="standard")
        assert app.timeline.agent_preset == "standard"
        assert app.timeline.agent_presets == PRESETS
        app._handle_preset_change("minimal")
    assert seen == ["minimal"]
    assert app.state.agent_preset == "minimal"
    assert app.timeline.agent_preset == "minimal"
    assert app.composer.agent_preset == "minimal"


def test_composer_placeholder_switches_hero_to_active() -> None:
    with ui.column():
        app = MthApp()
        assert app.composer.input._props.get("placeholder") == DEFAULT_PLACEHOLDER
        app.state.add_turn("hello")
        app._sync_header_chrome()
        assert app.composer.input._props.get("placeholder") == ACTIVE_PLACEHOLDER
        # Fresh session switches back to the hero copy.
        app.state.create_session(title="New Session")
        app._sync_header_chrome()
        assert app.composer.input._props.get("placeholder") == DEFAULT_PLACEHOLDER


def test_composer_placeholder_custom_copy_is_preserved() -> None:
    """A host-customized placeholder outside the DSH pair is never overwritten."""
    with ui.column():
        app = MthApp()
        app.composer.set_placeholder("Custom hint")
        app.state.add_turn("hello")
        app._sync_header_chrome()
        assert app.composer.input._props.get("placeholder") == "Custom hint"


def test_more_menu_copy_feedback_and_open_in() -> None:
    copied: list[bool] = []
    opened: list[str] = []
    feedback: list[tuple[str, str]] = []
    with ui.column():
        app = MthApp(
            on_copy_session_markdown=lambda: copied.append(True),
            on_open_in_app=opened.append,
            on_feedback=lambda turn_id, rating: feedback.append((turn_id, rating)),
        )
        app.state.add_turn("hello")
        app._sync_header_chrome()
        texts = _menu_item_texts(app.more_menu_btn)
        assert "Copy Session as Markdown" in texts
        assert "Feedback" in texts
        assert "Open in" not in texts  # no host apps yet -> entry absent (DSH)

        _click(_find_menu_item(app.more_menu_btn, "Copy Session as Markdown"))
        assert copied == [True]

        app.set_open_in_apps([{"id": "vscode", "label": "VS Code"}])
        texts = _menu_item_texts(app.more_menu_btn)
        assert "Open in" in texts
        assert "VS Code" in texts
        _click(_find_menu_item(app.more_menu_btn, "VS Code"))
        assert opened == ["vscode"]

        _click(_find_menu_item(app.more_menu_btn, "Feedback"))
        dialogs = _find_dialogs(app)
        assert dialogs
        assert "Feedback" in _label_texts(dialogs[-1])


def test_feedback_dialog_submits_to_host_seam() -> None:
    feedback: list[tuple[str, str]] = []
    with ui.column():
        app = MthApp(
            on_feedback=lambda turn_id, rating: feedback.append((turn_id, rating))
        )
        app._open_feedback_dialog()
        dialog = _find_dialogs(app)[-1]
        for element in dialog.descendants():
            if isinstance(element, ui.input):
                element.set_value("great session")
        submits = [
            element
            for element in dialog.descendants()
            if isinstance(element, ui.button) and element.text == "Submit"
        ]
        assert len(submits) == 1
        _click(submits[0])
    assert feedback and feedback[0][0] == ""
    assert "great session" in feedback[0][1]
