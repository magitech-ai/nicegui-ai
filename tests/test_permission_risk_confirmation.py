"""Permission risk-confirmation parity (dsh RiskConfirmation).

Elevated presets (danger-full-access / auto) gate behind an acknowledgement
checkbox with dsh accessEn copy; the enable action stays unavailable until
the box is checked, and cancel applies nothing.
"""

from __future__ import annotations

from typing import Any

from nicegui import events, ui

from nicegui_ai.mth.composer import MthComposer


def _client_elements(composer: MthComposer) -> list[Any]:
    return list(composer.client.elements.values())  # type: ignore[attr-defined]


def _find(composer: MthComposer, class_name: str, text: str | None = None) -> Any:
    matches = [
        element
        for element in _client_elements(composer)
        if element.__class__.__name__ == class_name
        and (text is None or getattr(element, "text", None) == text)
    ]
    assert matches, f"{class_name} with text={text!r} not found"
    return matches[0]


def _click(element: Any, composer: MthComposer) -> None:
    for listener in element._event_listeners.values():
        if listener.type == "click":
            events.handle_event(
                listener.handler,
                events.GenericEventArguments(
                    sender=element,
                    client=composer.client,
                    args={},  # type: ignore[attr-defined]
                ),
            )
            return
    raise AssertionError(f"no click listener on {element!r}")


def _texts(composer: MthComposer) -> list[str]:
    return [
        str(element.text)
        for element in _client_elements(composer)
        if element.__class__.__name__ in ("Label", "Button", "Checkbox")
        and getattr(element, "text", "")
    ]


def test_full_access_dialog_gates_on_acknowledgement() -> None:
    with ui.column():
        changes: list[str] = []
        composer = MthComposer(on_permission_change=changes.append)
        composer._request_permission_change("danger-full-access")
        texts = _texts(composer)
        assert "Enable Full access?" in texts
        assert any("Only use it when you trust the current task." in t for t in texts)
        assert "I understand the risks and want to continue" in texts
        enable = _find(composer, "Button", "Enable Full access")
        assert enable.enabled is False
        _find(composer, "Checkbox").set_value(True)
        assert enable.enabled is True
        _click(enable, composer)
        assert composer.permission_preset == "danger-full-access"
        assert changes == ["danger-full-access"]


def test_auto_dialog_copy_and_gating() -> None:
    with ui.column():
        changes: list[str] = []
        composer = MthComposer(on_permission_change=changes.append)
        composer._request_permission_change("auto")
        texts = _texts(composer)
        assert "Enable Auto review (experimental)?" in texts
        assert any("can falsely allow or deny actions" in t for t in texts)
        assert "I understand these risks and want to continue" in texts
        enable = _find(composer, "Button", "Enable Auto review")
        assert enable.enabled is False
        assert composer.permission_preset != "auto"
        assert changes == []


def test_cancel_applies_nothing() -> None:
    with ui.column():
        changes: list[str] = []
        composer = MthComposer(on_permission_change=changes.append)
        before = composer.permission_preset
        composer._request_permission_change("danger-full-access")
        _click(_find(composer, "Button", "Cancel"), composer)
        assert composer.permission_preset == before
        assert changes == []


def test_non_elevated_applies_without_dialog() -> None:
    with ui.column():
        changes: list[str] = []
        composer = MthComposer(on_permission_change=changes.append)
        composer._request_permission_change("read-only")
        assert composer.permission_preset == "read-only"
        assert changes == ["read-only"]
        assert "Enable Full access?" not in _texts(composer)


def test_already_current_elevated_skips_dialog() -> None:
    with ui.column():
        changes: list[str] = []
        composer = MthComposer(on_permission_change=changes.append)
        composer._set_permission("danger-full-access")
        changes.clear()
        composer._request_permission_change("danger-full-access")
        assert "I understand the risks and want to continue" not in _texts(composer)
        assert changes == ["danger-full-access"]


def test_permission_labels_match_dsh() -> None:
    with ui.column():
        composer = MthComposer()
        assert composer._permission_label("read-only") == "Read Only"
        assert composer._permission_label("danger-full-access") == "Full access"
        assert composer._permission_label("workspace-write") == "Workspace Write"
        assert composer._permission_label("auto") == "Auto review"
        composer.set_permission_presets(
            [{"value": "auto", "name": "zzz-custom"}], current="auto"
        )
        # dsh overrides the auto label from locale copy regardless of host name.
        assert composer._permission_label("auto") == "Auto review"
        texts = [
            str(descendant.text)
            for descendant in composer._permission_menu.descendants()
            if descendant.__class__.__name__ == "Label"
        ]
        assert "EXP" in texts
