"""Probes for bounded image/PDF/Office previews in the Inspector document pane."""

from __future__ import annotations

from typing import Any

import pytest
from nicegui import ui

import nicegui_ai.mth.inspector_drawer as inspector_module
from nicegui_ai.mth import MthDiffItem, MthInspectorDrawer


def test_binary_preview_routes_images_pdf_and_unsupported_formats() -> None:
    with ui.column():
        drawer = MthInspectorDrawer()
        view = drawer.diff_view

        drawer.show_binary_preview(
            "shot.png", "image/png", "data:image/png;base64,iVBORw0KGgo="
        )
        assert view.binary_preview == (
            "shot.png",
            "image/png",
            "data:image/png;base64,iVBORw0KGgo=",
        )
        assert view.diff_item is None
        assert drawer.active_tab == "diff"

        view.set_binary_preview(
            "report.pdf", "application/pdf", "data:application/pdf;base64,JVBERi0="
        )
        assert view.binary_preview[1] == "application/pdf"

        view.set_binary_preview(
            "notes.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "data:application/vnd.openxmlformats-officedocument.wordprocessingml.document;base64,UEsD",
        )
        assert view.binary_preview[0] == "notes.docx"

        view.update_diff(MthDiffItem(file_path="a.py", new_content="x = 1"))
        assert view.binary_preview is None
        assert view.diff_item is not None


def test_binary_preview_renders_bounded_escaped_html(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The rendered HTML, not just stored state, carries routing and safety caps."""
    rendered: list[str] = []
    original_html = inspector_module.ui.html

    def capture_html(content: object = "", *args: Any, **kwargs: Any) -> Any:
        rendered.append(str(content))
        return original_html(content, *args, **kwargs)

    monkeypatch.setattr(inspector_module.ui, "html", capture_html)
    with ui.column():
        drawer = MthInspectorDrawer()
        view = drawer.diff_view

        rendered.clear()
        drawer.show_binary_preview(
            "shot.png", "image/png", "data:image/png;base64,iVBORw0KGgo="
        )
        assert len(rendered) == 1
        image_html = rendered[0]
        assert "<img" in image_html
        assert 'src="data:image/png;base64,iVBORw0KGgo="' in image_html
        assert "max-height:60vh" in image_html
        assert "object-fit:contain" in image_html

        rendered.clear()
        view.set_binary_preview(
            "report.pdf", "application/pdf", "data:application/pdf;base64,JVBERi0="
        )
        assert len(rendered) == 1
        pdf_html = rendered[0]
        assert "<iframe" in pdf_html
        assert "height:70vh" in pdf_html
        assert 'sandbox="allow-scripts allow-same-origin"' in pdf_html

        rendered.clear()
        view.set_binary_preview(
            "notes.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "data:application/vnd.openxmlformats-officedocument.wordprocessingml.document;base64,UEsD",
        )
        assert rendered == []

        # Hostile data URLs and names must be escaped before entering HTML.
        rendered.clear()
        view.set_binary_preview(
            'bad"><script>',
            "image/png",
            'data:image/png;base64,x" onerror="alert(1)',
        )
        assert len(rendered) == 1
        hostile = rendered[0]
        assert 'onerror="alert(1)"' not in hostile
        assert "&quot;" in hostile
        assert "<script>" not in hostile
        assert "&lt;script&gt;" in hostile
