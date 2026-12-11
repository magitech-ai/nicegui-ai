"""Per-turn and per-step observability stats view (client-ui-stats)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from nicegui import ui

from .stats_pills import format_duration


def _as_int(value: Any) -> int:
    """Read a host-supplied numeric field without letting bad stats crash the UI."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


class MthStatsView(ui.column):
    """Per-turn and per-step context, timing, cache, and cost breakdown view."""

    def __init__(
        self,
        on_refresh: Callable[[], Any] | None = None,
        on_context_window: Callable[[int], Any] | None = None,
    ) -> None:
        super().__init__()
        self.on_refresh = on_refresh
        self.on_context_window = on_context_window
        self.stats_data: dict[str, Any] = {}
        self.scope: str = "turns"  # "turns" | "steps"
        self.classes("w-full flex-grow overflow-hidden flex flex-col px-6 py-4 gap-3")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        summary = dict(self.stats_data.get("summary") or {})
        turns = list(self.stats_data.get("turns") or [])
        steps = list(self.stats_data.get("steps") or [])

        with self:
            with ui.row().classes(
                "w-full max-w-5xl mx-auto items-center justify-between gap-2 pb-2 border-b mth-border-seam"
            ):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("analytics", size="18px").classes("mth-ink-accent")
                    ui.label("Session Stats").classes(
                        "text-sm font-semibold mth-ink-primary"
                    )
                with ui.row().classes("items-center gap-1.5"):
                    for key, label in (("turns", "By Turn"), ("steps", "By Step")):
                        active = self.scope == key
                        ui.button(
                            label,
                            on_click=lambda _, k=key: self._set_scope(k),
                        ).props("dense flat no-caps size=xs").classes(
                            "px-2.5 py-1 rounded-xl text-xs "
                            + (
                                "mth-row-selected border mth-ink-primary font-semibold"
                                if active
                                else "mth-ink-secondary mth-row-hover"
                            )
                        )
                    if self.on_refresh is not None:
                        ui.button(icon="refresh", on_click=self.on_refresh).props(
                            "dense flat round size=xs"
                        ).classes("mth-ink-secondary").tooltip("Refresh stats")

            with ui.row().classes("w-full max-w-5xl mx-auto gap-2 flex-wrap"):
                cache_pct = summary.get("cacheHitPercent")
                cache_str = f"{cache_pct}%" if cache_pct is not None else "N/A"
                ctx_used = _as_int(summary.get("contextTokens", 0))
                ctx_win = _as_int(summary.get("contextWindow", 0))
                ctx_str = (
                    f"{ctx_used:,} / {ctx_win:,}" if ctx_win > 0 else f"{ctx_used:,}"
                )
                kpis = (
                    (
                        "Turns / Steps",
                        f"{summary.get('turns', 0)} / {summary.get('steps', 0)}",
                    ),
                    ("Decode Speed", f"{float(summary.get('tps', 0.0)):.1f} tok/s"),
                    ("LLM Time", format_duration(float(summary.get("llmMs", 0.0)))),
                    ("Tool Time", format_duration(float(summary.get("toolMs", 0.0)))),
                    ("Cache Hit", cache_str),
                    ("Context", ctx_str),
                    ("Total Tokens", f"{int(summary.get('totalTokens', 0)):,}"),
                    ("Cost (USD)", f"${float(summary.get('costUsd', 0.0)):.4f}"),
                )
                for title, val in kpis:
                    with ui.card().classes(
                        "mth-elevated rounded-xl px-3 py-2 gap-0.5 shadow-none min-w-[115px]"
                    ):
                        ui.label(title).classes("text-[10px] mth-ink-muted uppercase")
                        ui.label(val).classes(
                            "text-xs font-semibold mth-font-mono mth-ink-primary"
                        )

            rows = turns if self.scope == "turns" else steps
            with ui.scroll_area().classes("w-full flex-grow"):
                with ui.column().classes("w-full max-w-5xl mx-auto gap-1.5 pb-12"):
                    if not rows:
                        ui.label("No turn or step telemetry recorded yet.").classes(
                            "text-xs mth-ink-muted py-6"
                        )
                        return
                    for row in rows:
                        self._render_row(row)

    def _render_row(self, row: Mapping[str, Any]) -> None:
        is_step = "step" in row
        head = (
            f"Turn {row.get('turn', 0)} · Step {row.get('step', 0)}"
            if is_step
            else f"Turn {row.get('turn', 0)} ({row.get('steps', 0)} steps)"
        )
        cache_pct = row.get("cacheHitPercent")
        cache_str = f"{cache_pct}%" if cache_pct is not None else "N/A"
        with ui.card().classes(
            "w-full mth-elevated rounded-xl p-3 gap-1.5 shadow-none"
        ):
            with ui.row().classes(
                "w-full items-center justify-between gap-2 flex-wrap"
            ):
                with ui.row().classes("items-center gap-2"):
                    ui.label(head).classes(
                        "text-xs font-semibold mth-font-mono mth-ink-primary"
                    )
                    if row.get("model"):
                        ui.label(str(row["model"])).classes(
                            "text-[11px] mth-font-mono mth-recessed mth-ink-accent px-2 py-0.5 rounded-lg"
                        )
                ui.label(
                    f"${float(row.get('costUsd', 0.0)):.4f} · {float(row.get('tps', 0.0)):.1f} tok/s"
                ).classes("text-[11px] mth-font-mono mth-ink-pass")

            with ui.row().classes(
                "w-full items-center gap-4 flex-wrap text-[11px] mth-font-mono mth-ink-secondary"
            ):
                ui.label(f"Ctx: {int(row.get('contextTokens', 0)):,}")
                ui.label(f"TTFT: {format_duration(float(row.get('ttftMs', 0.0)))}")
                ui.label(f"LLM: {format_duration(float(row.get('llmMs', 0.0)))}")
                ui.label(f"Tools: {format_duration(float(row.get('toolMs', 0.0)))}")
                ui.label(f"In: {int(row.get('uncachedInputTokens', 0)):,}")
                ui.label(
                    f"Cache R/W: {int(row.get('cacheReadTokens', 0)):,}/{int(row.get('cacheWriteTokens', 0)):,} ({cache_str})"
                )
                ui.label(f"Out: {int(row.get('outputTokens', 0)):,}")

    def _set_scope(self, scope: str) -> None:
        self.scope = scope
        self._build_ui()

    def set_stats(self, data: Mapping[str, Any]) -> None:
        """Replace displayed stats payload, publish its context window, and repaint."""
        self.stats_data = dict(data)
        summary = dict(self.stats_data.get("summary") or {})
        window = _as_int(summary.get("contextWindow", 0))
        if window > 0 and self.on_context_window is not None:
            self.on_context_window(window)
        self._build_ui()


__all__ = ["MthStatsView"]
