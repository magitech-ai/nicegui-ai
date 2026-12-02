"""Composer statistics pills with anchored popovers matching DSH behavior."""

from __future__ import annotations

from nicegui import ui

from .state import MthSessionStats


def format_duration(ms: float) -> str:
    """Format duration in milliseconds to human readable compact time."""
    if ms <= 0:
        return "0.0s"
    s = ms / 1000.0
    if s < 60:
        return f"{s:.1f}s"
    m = int(s // 60)
    rem_s = int(s % 60)
    return f"{m}m {rem_s}s"


class MthStatsPills(ui.row):
    """Subtle stats pills shown when turn telemetry exists, with anchored breakdown menus."""

    def __init__(self, metrics: MthSessionStats | None = None) -> None:
        super().__init__()
        self.metrics = metrics or MthSessionStats()
        self.classes("items-center gap-2 px-1 py-0.5 text-xs select-none flex-nowrap")
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("items-center gap-2 flex-nowrap"):
                # 1. Activity Pill with anchored popover menu
                self.activity_pill = (
                    ui.button()
                    .props("dense flat no-caps size=sm")
                    .classes(
                        "mth-recessed mth-ink-secondary hover:mth-ink-primary rounded-full px-2.5 py-0.5 flex items-center gap-1.5 whitespace-nowrap"
                    )
                )
                with self.activity_pill:
                    ui.icon("speed", size="14px").classes("mth-ink-accent")
                    self.activity_label = ui.label("0.0 tok/s").classes(
                        "mth-font-mono text-[11px]"
                    )
                    self.activity_menu = ui.menu().classes(
                        "mth-menu-surface p-3 min-w-[260px]"
                    )
                    with self.activity_menu:
                        self._populate_activity_rows()

                # 2. Usage Pill with anchored popover menu
                self.usage_pill = (
                    ui.button()
                    .props("dense flat no-caps size=sm")
                    .classes(
                        "mth-recessed mth-ink-secondary hover:mth-ink-primary rounded-full px-2.5 py-0.5 flex items-center gap-1.5 whitespace-nowrap"
                    )
                )
                with self.usage_pill:
                    ui.icon("storage", size="14px").classes("mth-ink-pass")
                    self.usage_label = ui.label("0 tokens").classes(
                        "mth-font-mono text-[11px]"
                    )
                    self.usage_menu = ui.menu().classes(
                        "mth-menu-surface p-3 min-w-[260px]"
                    )
                    with self.usage_menu:
                        self._populate_usage_rows()

            self._refresh_labels()

    def _populate_activity_rows(self) -> None:
        tps = self.metrics.tokens_per_second()
        ttft_avg = (
            self.metrics.ttft_ms / self.metrics.ttft_steps
            if self.metrics.ttft_steps > 0
            else 0.0
        )
        ui.label("Session Activity & Timing").classes(
            "font-semibold text-xs mth-ink-primary pb-1.5 mb-1 border-b mth-border-seam w-full"
        )
        with ui.column().classes("w-full gap-1.5 text-xs mth-font-mono"):
            self._render_metric_row(
                "Decoding Speed", f"{tps:.1f} tok/s", "mth-ink-accent"
            )
            self._render_metric_row(
                "LLM Wall Time", format_duration(self.metrics.llm_ms)
            )
            self._render_metric_row(
                "Tool Execution", format_duration(self.metrics.tool_ms)
            )
            self._render_metric_row("TTFT Latency", format_duration(ttft_avg))
            self._render_metric_row(
                "Turns / Steps", f"{self.metrics.turns} / {self.metrics.steps}"
            )

    def _populate_usage_rows(self) -> None:
        cache_hit = self.metrics.cache_hit_percent()
        cache_hit_str = f"{cache_hit}%" if cache_hit is not None else "N/A"
        ui.label("Session Token Accounting").classes(
            "font-semibold text-xs mth-ink-primary pb-1.5 mb-1 border-b mth-border-seam w-full"
        )
        with ui.column().classes("w-full gap-1.5 text-xs mth-font-mono"):
            self._render_metric_row(
                "Total Tokens", f"{self.metrics.total_tokens():,}", "mth-ink-pass"
            )
            self._render_metric_row("Cache Hit Ratio", cache_hit_str, "mth-ink-pass")
            self._render_metric_row(
                "Uncached Input", f"{self.metrics.uncached_input_tokens:,}"
            )
            self._render_metric_row("Cache Read", f"{self.metrics.cache_read_tokens:,}")
            self._render_metric_row(
                "Cache Write", f"{self.metrics.cache_write_tokens:,}"
            )
            self._render_metric_row("Output", f"{self.metrics.output_tokens:,}")

    def _refresh_labels(self) -> None:
        tps = self.metrics.tokens_per_second()
        speed_str = f"{tps:.1f} tok/s" if tps > 0 else "0.0 tok/s"
        if self.metrics.steps > 0:
            act_text = (
                f"Turn {self.metrics.turns} · Step {self.metrics.steps} · {speed_str}"
            )
        else:
            act_text = speed_str
        self.activity_label.set_text(act_text)

        total = self.metrics.total_tokens()
        cache_hit = self.metrics.cache_hit_percent()
        if cache_hit is not None:
            usage_text = f"{total:,} tokens · Cache {cache_hit}%"
        else:
            usage_text = f"{total:,} tokens"
        self.usage_label.set_text(usage_text)

        has_data = self.metrics.steps > 0 or total > 0
        if has_data:
            self.classes(remove="hidden")
        else:
            self.classes(add="hidden")

        self.activity_menu.clear()
        with self.activity_menu:
            self._populate_activity_rows()
        self.usage_menu.clear()
        with self.usage_menu:
            self._populate_usage_rows()

    def update_metrics(self, metrics: MthSessionStats) -> None:
        """Update metrics and refresh UI labels and anchored popover menus."""
        self.metrics = metrics
        self._refresh_labels()

    def _show_activity_dialog(self) -> None:
        """Programmatic entrypoint opening the activity breakdown popover."""
        self.activity_menu.open()

    def _show_usage_dialog(self) -> None:
        """Programmatic entrypoint opening the token usage breakdown popover."""
        self.usage_menu.open()

    def _render_metric_row(
        self, label: str, value: str, value_class: str = "mth-ink-primary"
    ) -> None:
        with ui.row().classes(
            "w-full justify-between items-center py-0.5 border-b mth-border-seam"
        ):
            ui.label(label).classes("mth-ink-secondary font-sans")
            ui.label(value).classes(f"font-semibold {value_class}")
