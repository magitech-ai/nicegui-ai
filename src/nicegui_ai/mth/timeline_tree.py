"""Hierarchical timeline task tree panel for MthInspectorDrawer."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from nicegui import ui


class MthTimelineTreePanel(ui.column):
    """Displays hierarchical ``timeline`` task trees and user annotations."""

    def __init__(
        self,
        on_refresh: Callable[[], Any] | None = None,
        on_annotate: Callable[[str, str | None], Any] | None = None,
    ) -> None:
        super().__init__()
        self.on_refresh = on_refresh
        self.on_annotate = on_annotate
        self.state: dict[str, Any] = {}
        self.classes("w-full flex-grow p-3 overflow-y-auto gap-2")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            with ui.row().classes(
                "w-full items-center justify-between pb-2 border-b mth-border-seam"
            ):
                with ui.row().classes("items-center gap-1.5"):
                    ui.icon("account_tree", size="16px").classes("mth-ink-accent")
                    ui.label("Timeline Task Tree").classes(
                        "text-xs font-semibold mth-ink-primary"
                    )
                if self.on_refresh is not None:
                    ui.button(icon="refresh", on_click=self.on_refresh).props(
                        "dense flat round size=xs"
                    ).classes("mth-ink-secondary").tooltip("Refresh task tree")

            trees = list(self.state.get("trees") or [])
            if not trees:
                ui.label("No timeline task trees recorded yet.").classes(
                    "text-xs mth-ink-muted py-4"
                )
                return

            active_id = self.state.get("activeTreeId")
            for tree in trees:
                is_active = tree.get("id") == active_id
                tasks = list(tree.get("tasks") or [])
                done_count = sum(1 for t in tasks if t.get("status") == "completed")
                with ui.card().classes(
                    "w-full mth-elevated rounded-xl p-3 gap-2 shadow-none"
                ):
                    with ui.row().classes("w-full items-center justify-between gap-2"):
                        ui.label(
                            str(tree.get("title") or tree.get("id") or "Tree")
                        ).classes("text-xs font-semibold mth-ink-primary truncate")
                        badge = f"{done_count}/{len(tasks)}" + (
                            " · ACTIVE" if is_active else ""
                        )
                        ui.label(badge).classes(
                            "text-[10px] mth-font-mono mth-recessed mth-ink-accent px-2 py-0.5 rounded-full"
                        )
                    if tree.get("description"):
                        ui.label(str(tree["description"])).classes(
                            "text-[11px] mth-ink-secondary"
                        )
                    self._render_task_hierarchy(tasks)

            annotations = list(self.state.get("annotations") or [])
            if annotations:
                with ui.card().classes(
                    "w-full mth-elevated rounded-xl p-3 gap-1 shadow-none"
                ):
                    ui.label(f"Annotations ({len(annotations)})").classes(
                        "text-xs font-semibold mth-ink-secondary"
                    )
                    for note in annotations[-10:]:
                        ui.label(f"• {note.get('text', '')}").classes(
                            "text-[11px] mth-ink-primary"
                        )

            if self.on_annotate is not None:
                with ui.row().classes("w-full items-center gap-1.5 pt-1"):
                    note_in = (
                        ui.input(placeholder="Add annotation...")
                        .props("dense outlined")
                        .classes("flex-grow text-xs")
                    )

                    def _send_note() -> None:
                        text = str(note_in.value or "").strip()
                        if text and self.on_annotate is not None:
                            note_in.set_value("")
                            self.on_annotate(text, None)

                    ui.button(icon="send", on_click=_send_note).props(
                        "dense flat round size=sm"
                    ).classes("mth-ink-accent")

    def _render_task_hierarchy(self, tasks: list[Mapping[str, Any]]) -> None:
        children_by_parent: dict[str | None, list[Mapping[str, Any]]] = {}
        known_ids = {str(t.get("id", "")) for t in tasks}
        for task in tasks:
            raw_parent = task.get("parent")
            parent_key = (
                str(raw_parent)
                if isinstance(raw_parent, str) and raw_parent in known_ids
                else None
            )
            children_by_parent.setdefault(parent_key, []).append(task)

        visited: set[str] = set()

        def _visit(parent_id: str | None, depth: int) -> None:
            if depth >= 50:
                return
            for task in children_by_parent.get(parent_id, []):
                task_id = str(task.get("id", ""))
                if task_id and task_id in visited:
                    continue
                if task_id:
                    visited.add(task_id)
                status = str(task.get("status", "pending"))
                status_cls = {
                    "completed": "mth-ink-pass",
                    "failed": "mth-ink-danger",
                    "in_progress": "mth-ink-accent",
                }.get(status, "mth-ink-muted")
                pad = min(depth, 4) * 3
                with ui.row().classes(
                    f"w-full items-center justify-between gap-2 pl-{pad} py-0.5 text-xs"
                ):
                    ui.label(str(task.get("title") or task_id)).classes(
                        "mth-ink-primary truncate flex-grow"
                    )
                    ui.label(status).classes(
                        f"text-[10px] mth-font-mono shrink-0 {status_cls}"
                    )
                if task_id:
                    _visit(task_id, depth + 1)

        _visit(None, 0)

    def set_state(self, state: Mapping[str, Any]) -> None:
        """Replace displayed timeline state and repaint."""
        self.state = dict(state)
        self._build_ui()


__all__ = ["MthTimelineTreePanel"]
