"""Probes for bounded image/PDF/Office previews in the Inspector document pane."""

from __future__ import annotations

from nicegui import ui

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
