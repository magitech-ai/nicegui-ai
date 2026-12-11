"""Host-backed workspace file-tree probes (PARITY row 163)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nicegui import ui

import nicegui_ai.mth.inspector_drawer as inspector_drawer
from nicegui_ai.mth.inspector_drawer import (
    MthDiffPreview,
    MthFileTree,
    MthInspectorDrawer,
)
from nicegui_ai.mth.state import MthDiffItem


def test_host_backed_tree_uses_callbacks() -> None:
    listed: list[str] = []
    read: list[str] = []
    with ui.column():
        tree = MthFileTree(
            workspace_root="/ws",
            on_list_dir=listed.append,
            on_read_file=read.append,
        )
        assert tree.host_backed is True
        # No cached listing: shows a loading state and requests the host data.
        assert listed == ["/ws"]
        tree.set_entries(
            "/ws",
            [
                {"name": "a.txt", "type": "file"},
                {"name": "sub", "type": "directory"},
                "not-a-dict",
            ],
        )
        assert [row["name"] for row in tree.entries["/ws"]] == ["a.txt", "sub"]
        tree._handle_click("/ws/a.txt")
        assert read == ["/ws/a.txt"]
        # A directory expansion requests its own listing.
        tree.set_entries("/ws/sub", [{"name": "nested.py", "type": "file"}])
        assert "/ws/sub" in tree.entries


def test_host_listing_error_is_visible() -> None:
    with ui.column():
        tree = MthFileTree(workspace_root="/ws", on_list_dir=lambda _p: None)
        tree.set_loading_error("permission denied")
        assert tree.loading_error == "permission denied"
        labels = [
            element.text
            for element in tree.descendants()
            if element.__class__.__name__ == "Label"
        ]
        assert any("permission denied" in str(text) for text in labels)


def test_without_host_callback_the_tree_and_preview_are_honest(
    monkeypatch: Any, tmp_path: Any
) -> None:
    """No callback means no server-FS fallback: show an honest unavailable state (#33)."""

    class NoIoPath(Path):
        def _forbidden(self, *args: Any, **kwargs: Any) -> Any:
            raise AssertionError("inspector touched the NiceGUI server filesystem")

        exists = is_dir = is_file = iterdir = read_text = _forbidden

    monkeypatch.setattr(inspector_drawer, "Path", NoIoPath)

    with ui.column():
        tree = MthFileTree(workspace_root=str(tmp_path))
        assert tree.host_backed is False
        labels = [
            str(getattr(element, "text", ""))
            for element in tree.descendants()
            if element.__class__.__name__ == "Label"
        ]
        assert any("require a connected host" in text for text in labels)

        selected: list[str] = []
        tree.on_file_select = selected.append
        tree._handle_click(str(tmp_path / "sample.txt"))
        assert selected == [str(tmp_path / "sample.txt")]

        drawer = MthInspectorDrawer(workspace_root=str(tmp_path))
        drawer.show_file(str(tmp_path / "sample.txt"))
        assert drawer.active_diff is not None
        assert "connected host" in drawer.active_diff.diff_text


def test_show_file_routes_through_the_host_reader() -> None:
    read: list[str] = []
    with ui.column():
        drawer = MthInspectorDrawer(on_read_file=read.append)
        drawer.show_file("/ws/a.py")
    assert read == ["/ws/a.py"]


def test_bounded_source_preview_toggle() -> None:
    with ui.column():
        preview = MthDiffPreview(
            diff_item=MthDiffItem(
                file_path="a.py",
                new_content="print('hi')\n",
                diff_text="@@ -0,0 +1 @@\n+print('hi')",
            )
        )
        assert preview.plain_source is False
        preview._toggle_plain_source()
        assert preview.plain_source is True
        codes = [
            element
            for element in preview.descendants()
            if element.__class__.__name__ == "Code"
        ]
        assert codes and "print('hi')" in str(codes[0].content)
        preview.update_diff(
            MthDiffItem(file_path="a.py", new_content="x", diff_text="x")
        )
        assert preview.plain_source is False
