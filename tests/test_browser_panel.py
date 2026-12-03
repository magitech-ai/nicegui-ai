"""Production browser-panel behavior probes (DSH ui-sidebar-browser parity)."""

from __future__ import annotations

from typing import Any

from nicegui import ui

from nicegui_ai.mth.app import MthApp
from nicegui_ai.mth.inspector_drawer import (
    MthBrowserPanel,
    MthInspectorDrawer,
)
from nicegui_ai.mth.state import MthCapabilities


def _find(panel: MthBrowserPanel) -> list[ui.element]:
    return list(panel.descendants())


def test_navigate_and_history() -> None:
    with ui.column():
        visited: list[str] = []
        panel = MthBrowserPanel(on_navigate=visited.append)
        panel.navigate("https://a.example/")
        panel.navigate("https://b.example/")
        assert panel.current_url == "https://b.example/"
        assert visited == ["https://a.example/", "https://b.example/"]
        panel.back()
        assert panel.current_url == "https://a.example/"
        panel.forward()
        assert panel.current_url == "https://b.example/"
        rev = panel.revision
        panel.reload()
        assert panel.revision > rev
        assert panel.current_url == "https://b.example/"


def test_invalid_address_keeps_last_page() -> None:
    with ui.column():
        panel = MthBrowserPanel(app_origin="http://127.0.0.1:3080")
        panel.navigate("http://127.0.0.1:3000")
        assert panel.current_url == "http://127.0.0.1:3000/"
        panel.navigate("http://127.0.0.1:3080/private")
        assert panel.current_url == "http://127.0.0.1:3000/"
        assert panel.error_message == (
            "This application's own origin cannot be previewed."
        )
        panel.navigate("file:///etc/passwd")
        assert panel.error_message == ("Only http and https URLs can be previewed.")


def test_iframe_is_escaped_and_sandboxed() -> None:
    with ui.column():
        panel = MthBrowserPanel()
        panel.navigate("https://example.com/a?x=1&y=2#z")
        html_elements = [
            element for element in _find(panel) if element.__class__.__name__ == "Html"
        ]
        rendered = str(html_elements[0].content)
        assert 'src="https://example.com/a?x=1&amp;y=2#z"' in rendered
        assert "allow-same-origin" in rendered
        assert "allow-top-navigation" not in rendered
        assert 'referrerpolicy="no-referrer"' in rendered

        panel._toggle_sandbox()
        assert panel.sandboxed is False
        html_elements = [
            element for element in _find(panel) if element.__class__.__name__ == "Html"
        ]
        rendered = str(html_elements[0].content)
        assert 'sandbox=""' in rendered


def test_external_open_respects_sandbox(monkeypatch: Any) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        "nicegui_ai.mth.inspector_drawer.ui.run_javascript", calls.append
    )
    with ui.column():
        panel = MthBrowserPanel()
        panel._open_external()  # no page yet: no call
        panel.navigate("https://example.com/")
        panel._open_external()
        assert len(calls) == 1
        assert "noopener,noreferrer" in calls[0]
        assert "https://example.com/" in calls[0]
        panel._toggle_sandbox()
        panel._open_external()  # unsandboxed: never auto-open externally
        assert len(calls) == 1


def test_app_applies_capabilities() -> None:
    with ui.column():
        app = MthApp()
        assert app.state.capabilities.browser is False
        app.apply_capabilities(MthCapabilities(browser=True, terminal=False))
        assert app.state.capabilities.browser is True
        assert app.inspector_drawer.browser_btn.visible is True
        # Terminal panel is hidden by capability as well (no button handle).
        app.inspector_drawer.set_tab("terminal")
        assert app.inspector_drawer.terminal.visible is False


def test_capability_gates_browser_tab() -> None:
    with ui.column():
        drawer = MthInspectorDrawer()
        assert drawer.capabilities.browser is False
        drawer.set_tab("browser")
        assert drawer.browser_btn.visible is False
        assert drawer.browser_panel.visible is False

        drawer.set_capabilities(MthCapabilities(browser=True))
        assert drawer.capabilities.browser is True
        assert drawer.browser_btn.visible is True
        drawer.set_tab("browser")
        assert drawer.browser_panel.visible is True

        # Turning the capability off while the tab is active returns to Start.
        drawer.set_capabilities(MthCapabilities(browser=False))
        assert drawer.active_tab == "diff"
        assert drawer.browser_btn.visible is False
        assert drawer.browser_panel.visible is False
