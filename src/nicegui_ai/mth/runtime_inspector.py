"""Native Animas + Session Inspector panel (fibers, projections, raw log, LLM fetches)."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from nicegui import ui


class MthRuntimeInspectorPanel(ui.column):
    """Native Animas + Session Inspector panel with 4 live developer sub-views."""

    def __init__(self, on_refresh: Callable[[], Any] | None = None) -> None:
        super().__init__()
        self.on_refresh = on_refresh
        self.subtab: str = "animas"  # "animas" | "projections" | "events" | "fetches"
        self.type_filter: str = ""
        self.runtime_data: dict[str, Any] = {}
        self.session_data: dict[str, Any] = {}
        self.classes("w-full flex-grow p-3 overflow-hidden flex flex-col gap-2")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            with ui.row().classes(
                "w-full items-center justify-between pb-2 border-b mth-border-seam shrink-0"
            ):
                with ui.row().classes("items-center gap-1 flex-nowrap"):
                    for key, label in (
                        ("animas", "Animas"),
                        ("projections", "Projections"),
                        ("events", "Session Log"),
                        ("fetches", "LLM Fetches"),
                    ):
                        active = self.subtab == key
                        ui.button(
                            label,
                            on_click=lambda _, k=key: self._set_subtab(k),
                        ).props("dense flat no-caps size=xs").classes(
                            "text-[11px] px-2 py-1 rounded-lg "
                            + (
                                "mth-row-selected border mth-ink-primary font-semibold"
                                if active
                                else "mth-ink-secondary mth-row-hover"
                            )
                        )
                if self.on_refresh is not None:
                    ui.button(icon="refresh", on_click=self.on_refresh).props(
                        "dense flat round size=xs"
                    ).classes("mth-ink-secondary").tooltip("Refresh inspector")

            with ui.scroll_area().classes("w-full flex-grow"):
                with ui.column().classes("w-full gap-2 pb-6"):
                    if self.subtab == "animas":
                        self._render_animas()
                    elif self.subtab == "projections":
                        self._render_projections()
                    elif self.subtab == "events":
                        self._render_events()
                    else:
                        self._render_fetches()

    def _render_animas(self) -> None:
        fibers = list(self.runtime_data.get("fibers") or [])
        services = list(self.runtime_data.get("services") or [])
        if not fibers and not services:
            ui.label("No Animas runtime snapshot loaded.").classes(
                "text-xs mth-ink-muted py-4"
            )
            return
        if services:
            with ui.card().classes(
                "w-full mth-elevated rounded-xl p-2.5 gap-1 shadow-none"
            ):
                ui.label(f"Services ({len(services)})").classes(
                    "text-xs font-semibold mth-ink-secondary"
                )
                for svc in services:
                    with ui.row().classes(
                        "w-full items-center justify-between text-[11px] mth-font-mono"
                    ):
                        ui.label(str(svc.get("name", ""))).classes("mth-ink-primary")
                        ui.label(str(svc.get("type", ""))).classes("mth-ink-muted")

        with ui.card().classes(
            "w-full mth-elevated rounded-xl p-2.5 gap-1.5 shadow-none"
        ):
            ui.label(f"Fiber Tree ({len(fibers)})").classes(
                "text-xs font-semibold mth-ink-secondary"
            )
            for fiber in fibers:
                state = str(fiber.get("state", "UNKNOWN"))
                state_cls = (
                    "mth-ink-pass"
                    if state == "ACTIVE"
                    else (
                        "mth-ink-danger" if state == "FAILED" else "mth-ink-secondary"
                    )
                )
                with ui.column().classes(
                    "w-full mth-recessed rounded-lg p-2 gap-0.5 text-[11px] mth-font-mono"
                ):
                    with ui.row().classes("w-full items-center justify-between gap-2"):
                        ui.label(
                            f"[{fiber.get('uid')}] {fiber.get('name', '')}"
                        ).classes("mth-ink-primary font-semibold truncate")
                        ui.label(state).classes(f"text-[10px] shrink-0 {state_cls}")
                    svcs = fiber.get("services") or []
                    if svcs:
                        ui.label(f"provides: {', '.join(svcs)}").classes(
                            "text-[10px] mth-ink-accent"
                        )
                    if fiber.get("error"):
                        ui.label(f"error: {fiber['error']}").classes(
                            "text-[10px] mth-ink-danger"
                        )

    def _render_projections(self) -> None:
        proj = self.session_data.get("projections") or {}
        values = dict(proj.get("values") or {})
        as_of = proj.get("as_of_seq", 0)
        ui.label(f"Projections as of seq {as_of}").classes(
            "text-[11px] mth-font-mono mth-ink-muted"
        )
        if not values:
            ui.label("No session projections available.").classes(
                "text-xs mth-ink-muted py-2"
            )
            return
        for key, val in sorted(values.items()):
            with ui.expansion(str(key), icon="data_object").classes(
                "w-full text-xs mth-elevated rounded-xl shadow-none"
            ):
                ui.code(json.dumps(val, indent=2, default=str)).classes(
                    "w-full text-[11px] mth-font-mono mth-recessed rounded"
                )

    def _render_events(self) -> None:
        events = list(self.session_data.get("events") or [])
        with ui.row().classes(
            "w-full items-center gap-1.5 mth-recessed rounded-xl px-2.5 py-0.5"
        ):
            ui.icon("search", size="14px").classes("mth-ink-muted")
            filter_in = (
                ui.input(placeholder="Filter event type...", value=self.type_filter)
                .props("dense borderless")
                .classes("flex-grow text-xs mth-font-mono")
            )

            def _apply_filter(_e: Any) -> None:
                self.type_filter = str(filter_in.value or "").strip().lower()
                self._build_ui()

            filter_in.on("change", _apply_filter)

        filtered = [
            ev
            for ev in events
            if not self.type_filter
            or self.type_filter in str(ev.get("type", "")).lower()
        ]
        if not filtered:
            ui.label("No matching session events.").classes(
                "text-xs mth-ink-muted py-2"
            )
            return
        for ev in filtered[-100:]:
            with ui.expansion(
                f"#{ev.get('seq', 0)} {ev.get('type', '')}", icon="receipt_long"
            ).classes("w-full text-xs mth-elevated rounded-xl shadow-none"):
                ui.code(
                    json.dumps(ev.get("payload", {}), indent=2, default=str)
                ).classes("w-full text-[11px] mth-font-mono mth-recessed rounded")

    def _render_fetches(self) -> None:
        fetches = list(self.session_data.get("llmFetches") or [])
        if not fetches:
            ui.label("No LLM fetches recorded yet.").classes(
                "text-xs mth-ink-muted py-4"
            )
            return
        for fetch in fetches:
            head = f"#{fetch.get('seq', 0)} {fetch.get('type', '')}"
            with ui.card().classes(
                "w-full mth-elevated rounded-xl p-2.5 gap-1 shadow-none"
            ):
                with ui.row().classes("w-full items-center justify-between gap-2"):
                    ui.label(head).classes(
                        "text-[11px] font-semibold mth-font-mono mth-ink-primary"
                    )
                    model = fetch.get("model") or ""
                    if model:
                        ui.label(f"{fetch.get('provider', '')}/{model}").classes(
                            "text-[10px] mth-font-mono mth-ink-accent"
                        )
                if fetch.get("usage"):
                    ui.label(
                        f"usage: {json.dumps(fetch['usage'], default=str)}"
                    ).classes("text-[10px] mth-font-mono mth-ink-secondary")
                if fetch.get("error"):
                    ui.label(f"error: {fetch['error']}").classes(
                        "text-[10px] mth-font-mono mth-ink-danger"
                    )

    def _set_subtab(self, subtab: str) -> None:
        self.subtab = subtab
        self._build_ui()

    def set_snapshot(
        self,
        *,
        runtime_data: Mapping[str, Any] | None = None,
        session_data: Mapping[str, Any] | None = None,
    ) -> None:
        """Update runtime and/or session inspector snapshots and repaint."""
        if runtime_data is not None:
            self.runtime_data = dict(runtime_data)
        if session_data is not None:
            self.session_data = dict(session_data)
        self._build_ui()


__all__ = ["MthRuntimeInspectorPanel"]
