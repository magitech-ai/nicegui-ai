"""Context occupancy meter with anchored breakdown popover for token capacity."""

from __future__ import annotations

import math

from nicegui import ui

from .state import MthContextOccupancy, format_tokens


def _render_breakdown_content(occupancy: MthContextOccupancy) -> None:
    used = occupancy.used_tokens
    cap = occupancy.context_window
    pct = occupancy.percent()

    with ui.row().classes("w-full items-baseline justify-between"):
        with ui.row().classes("items-baseline gap-1.5"):
            ui.label(f"{pct}%").classes(
                "text-xl font-bold mth-font-mono mth-ink-primary"
            )
            ui.label("used").classes("text-xs mth-ink-secondary")
        ui.label(f"~{format_tokens(used)} / {format_tokens(cap)}").classes(
            "text-xs mth-font-mono mth-ink-muted"
        )

    total_cat = (
        occupancy.system_tokens + occupancy.tools_tokens + occupancy.message_tokens
    )
    if total_cat > 0 and cap > 0:
        sys_w = (occupancy.system_tokens / cap) * 100.0
        tools_w = (occupancy.tools_tokens / cap) * 100.0
        msg_w = (occupancy.message_tokens / cap) * 100.0
    else:
        sys_w = 0.0
        tools_w = 0.0
        msg_w = pct

    with ui.row().classes(
        "w-full h-2.5 mth-recessed rounded-full overflow-hidden gap-0.5 p-0.5"
    ):
        if sys_w > 0:
            ui.element("div").classes("h-full rounded-sm").style(
                f"width: {sys_w:.1f}%; background: var(--mg-accent-primary);"
            )
        if tools_w > 0:
            ui.element("div").classes("h-full rounded-sm").style(
                f"width: {tools_w:.1f}%; background: var(--mg-accent-solar);"
            )
        if msg_w > 0:
            ui.element("div").classes("h-full rounded-sm").style(
                f"width: {msg_w:.1f}%; background: var(--mg-status-pass-fg);"
            )

    with ui.column().classes("w-full gap-1.5 pt-1 text-xs"):
        for dot_color, label, tokens in (
            ("var(--mg-accent-primary)", "System Prompt", occupancy.system_tokens),
            ("var(--mg-accent-solar)", "Tool Schemas", occupancy.tools_tokens),
            (
                "var(--mg-status-pass-fg)",
                "Conversation History",
                occupancy.message_tokens,
            ),
            ("var(--mg-border-interactive)", "Available Capacity", max(0, cap - used)),
        ):
            with ui.row().classes("w-full items-center justify-between text-xs"):
                with ui.row().classes("items-center gap-2"):
                    ui.element("span").classes("w-2.5 h-2.5 rounded-full").style(
                        f"background: {dot_color};"
                    )
                    ui.label(label).classes("mth-ink-secondary")
                ui.label(f"~{format_tokens(tokens)}").classes(
                    "mth-font-mono mth-ink-muted"
                )


class MthContextBreakdownDialog(ui.dialog):
    """Modal dialog displaying heuristic context breakdown by source category."""

    def __init__(self, occupancy: MthContextOccupancy) -> None:
        super().__init__()
        self.occupancy = occupancy
        self._build_ui()

    def _build_ui(self) -> None:
        with (
            self,
            ui.card().classes(
                "w-[360px] mth-elevated p-5 rounded-2xl flex flex-col gap-3"
            ),
        ):
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("donut_large", size="18px").classes("mth-ink-accent")
                    ui.label("Context Occupancy").classes(
                        "text-sm font-semibold mth-ink-primary"
                    )
                ui.button(icon="close", on_click=self.close).props(
                    "dense flat round size=sm"
                ).classes("mth-ink-muted")

            _render_breakdown_content(self.occupancy)

    def _render_legend_row(self, color_class: str, label: str, tokens: int) -> None:
        with ui.row().classes("w-full items-center justify-between text-xs"):
            with ui.row().classes("items-center gap-2"):
                ui.element("span").classes(f"w-2.5 h-2.5 rounded-full {color_class}")
                ui.label(label).classes("mth-ink-secondary")
            ui.label(f"~{format_tokens(tokens)}").classes("mth-font-mono mth-ink-muted")


class MthContextMeter(ui.button):
    """Circular ring token meter trigger with an anchored DSH-style popover."""

    def __init__(self, occupancy: MthContextOccupancy | None = None) -> None:
        super().__init__()
        self.occupancy = occupancy or MthContextOccupancy()
        self.props("dense flat no-caps size=xs").classes(
            "p-1.5 mth-row-hover rounded-lg transition-colors whitespace-nowrap shrink-0"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        pct = self.occupancy.percent()
        radius = 5.5
        circ = 2 * math.pi * radius
        fill_dash = (circ * pct) / 100.0

        ring_color = "var(--mg-accent-primary)"
        if pct >= 90:
            ring_color = "var(--mg-status-danger-fg)"
        elif pct >= 75:
            ring_color = "var(--mg-status-warn-fg)"

        with self:
            with ui.row().classes("items-center gap-1.5 flex-nowrap"):
                svg_html = (
                    f'<svg viewBox="0 0 14 14" width="14" height="14" class="block shrink-0">'
                    f'<circle cx="7" cy="7" r="{radius}" stroke="var(--mg-surface-seam)" stroke-width="2" fill="none" />'
                    f'<circle cx="7" cy="7" r="{radius}" stroke="{ring_color}" stroke-width="2" fill="none" '
                    f'stroke-dasharray="{fill_dash:.2f} {circ:.2f}" transform="rotate(-90 7 7)" />'
                    f"</svg>"
                )
                ui.html(svg_html)
                self.pct_label = ui.label(f"{pct:.0f}%").classes(
                    "text-[11px] mth-font-mono mth-ink-secondary"
                )

            with ui.menu().classes(
                "mth-menu-surface p-4 min-w-[300px] flex flex-col gap-3"
            ):
                ui.label("Context Occupancy").classes(
                    "text-xs font-semibold mth-ink-primary"
                )
                _render_breakdown_content(self.occupancy)

            self.tooltip(
                f"{pct}% of context used (~{format_tokens(self.occupancy.used_tokens)} / {format_tokens(self.occupancy.context_window)})"
            )

        # DSH renders nothing until a provider reports pressure and capacity.
        self.set_visibility(self.occupancy.context_window > 0)

    def set_occupancy(self, occupancy: MthContextOccupancy) -> None:
        """Update context occupancy and refresh gauge visuals."""
        self.occupancy = occupancy
        self._build_ui()

    def open_dialog(self) -> None:
        """Open detailed breakdown dialog."""
        dialog = MthContextBreakdownDialog(occupancy=self.occupancy)
        dialog.open()
