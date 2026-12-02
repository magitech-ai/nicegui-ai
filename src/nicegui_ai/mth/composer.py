"""DSH-parity Anchored Composer dock with inline / & @ popovers and Model/Effort menu."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from nicegui import ui

from .command_picker import DEFAULT_COMMANDS, MthCommandFastpicker
from .context_meter import MthContextMeter
from .state import (
    MthAttachment,
    MthCommandItem,
    MthContextOccupancy,
    MthGoalState,
    MthQueuedMessage,
    MthSessionStats,
    MthTodoItem,
    format_tokens,
)
from .stats_pills import MthStatsPills
from .tool_card import MthApprovalPanel


class MthModelSelectDialog(ui.dialog):
    """Searchable dialog for selecting LLM model and reasoning effort."""

    def __init__(
        self,
        current_model: str,
        available_models: list[str],
        reasoning_effort: str = "medium",
        on_select: Callable[[str, str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.selected_model = current_model
        self.available_models = available_models
        self.reasoning_effort = reasoning_effort
        self.on_select = on_select
        self.search_query = ""
        self._build_ui()

    def _build_ui(self) -> None:
        with (
            self,
            ui.card().classes(
                "w-[420px] mth-elevated p-4 rounded-2xl flex flex-col gap-3"
            ),
        ):
            with ui.row().classes(
                "w-full items-center justify-between pb-1 border-b mth-border-seam"
            ):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("tune", size="18px").classes("mth-ink-accent")
                    ui.label("Model & Effort").classes(
                        "text-sm font-semibold mth-ink-primary"
                    )
                ui.button(icon="close", on_click=self.close).props(
                    "dense flat round size=xs"
                ).classes("mth-ink-muted hover:mth-ink-primary")

            with ui.row().classes(
                "w-full items-center gap-2 mth-recessed px-2.5 py-1.5 rounded-xl"
            ):
                ui.icon("search", size="16px").classes("mth-ink-muted")
                self.search_input = (
                    ui.input(placeholder="Search models...")
                    .props("dense borderless autofocus")
                    .classes("flex-grow text-xs mth-ink-primary")
                )
                self.search_input.on("input", self._on_search)

            with ui.row().classes("w-full items-center justify-between py-1 px-1"):
                with ui.row().classes("items-center gap-1.5"):
                    ui.icon("psychology", size="16px").classes("mth-ink-accent")
                    ui.label("Reasoning effort").classes(
                        "text-xs mth-ink-secondary font-medium"
                    )

                self.effort_btn_group = ui.row().classes(
                    "items-center gap-1 mth-recessed p-0.5 rounded-xl"
                )
                with self.effort_btn_group:
                    for eff in ["low", "medium", "high"]:
                        is_active = eff == self.reasoning_effort
                        active_cls = (
                            "mth-btn-accent"
                            if is_active
                            else "mth-ink-secondary hover:mth-ink-primary"
                        )
                        ui.button(
                            eff.capitalize(),
                            on_click=lambda _, e=eff: self._set_effort(e),
                        ).props("dense flat no-caps size=xs").classes(
                            f"px-2.5 py-0.5 rounded-lg text-[11px] font-medium {active_cls}"
                        )

            self.model_list_container = ui.column().classes(
                "w-full gap-1 max-h-[220px] overflow-y-auto pr-1"
            )
            self._render_model_list()

            with ui.row().classes("w-full justify-end pt-2 border-t mth-border-seam"):
                ui.button("Apply", on_click=self._confirm).props(
                    "dense unelevated no-caps size=sm"
                ).classes("mth-btn-accent px-4")

    def _on_search(self, e: Any) -> None:
        self.search_query = (self.search_input.value or "").strip().lower()
        self._render_model_list()

    def _set_effort(self, effort: str) -> None:
        self.reasoning_effort = effort
        self.clear()
        self._build_ui()

    def _render_model_list(self) -> None:
        self.model_list_container.clear()
        filtered = [
            m
            for m in self.available_models
            if not self.search_query or self.search_query in m.lower()
        ]
        with self.model_list_container:
            for m in filtered:
                is_selected = m == self.selected_model
                with (
                    ui.row()
                    .classes(
                        "w-full items-center justify-between px-3 py-2 rounded-xl cursor-pointer "
                        + (
                            "mth-row-selected border"
                            if is_selected
                            else "mth-row-hover"
                        )
                    )
                    .on("click", lambda _, model_name=m: self._select_model(model_name))
                ):
                    with ui.row().classes("items-center gap-2"):
                        ui.icon("memory", size="16px").classes(
                            "mth-ink-accent" if is_selected else "mth-ink-muted"
                        )
                        ui.label(m).classes(
                            "mth-font-mono text-xs "
                            + (
                                "mth-ink-primary font-semibold"
                                if is_selected
                                else "mth-ink-secondary"
                            )
                        )
                    if is_selected:
                        ui.icon("check", size="16px").classes("mth-ink-accent")

    def _select_model(self, model_name: str) -> None:
        self.selected_model = model_name
        self._render_model_list()

    def _confirm(self) -> None:
        self.close()
        if self.on_select:
            self.on_select(self.selected_model, self.reasoning_effort)


class MthComposer(ui.column):
    """Streamlined DSH-parity Composer dock with single-row controls and inline popovers."""

    def __init__(
        self,
        on_send: Callable[[str], Any] | None = None,
        on_abort: Callable[[], Any] | None = None,
        on_model_change: Callable[[str, str], Any] | None = None,
        on_permission_change: Callable[[str], Any] | None = None,
        on_plan_toggle: Callable[[bool], Any] | None = None,
        on_teamwork_toggle: Callable[[bool], Any] | None = None,
        on_attachment_add: Callable[[MthAttachment], Any] | None = None,
        on_attachment_remove: Callable[[str], Any] | None = None,
        slash_commands: list[str] | None = None,
        placeholder: str = "Ask anything, / for commands, @ for files...",
        metrics: MthSessionStats | None = None,
        current_model: str = "default-chat",
        available_models: list[str] | None = None,
        permission_preset: str = "workspace-write",
        context_occupancy: MthContextOccupancy | None = None,
    ) -> None:
        super().__init__()
        self.on_send = on_send
        self.on_abort = on_abort
        self.on_model_change = on_model_change
        self.on_permission_change = on_permission_change
        self.on_plan_toggle = on_plan_toggle
        self.on_teamwork_toggle = on_teamwork_toggle
        self.on_attachment_add = on_attachment_add
        self.on_attachment_remove = on_attachment_remove

        self.slash_commands = slash_commands or [
            "/plan",
            "/goal",
            "/compact",
            "/permission",
            "/clear",
            "/export",
            "/help",
        ]
        self.is_running = False
        self.current_model = current_model
        self.available_models = available_models or [
            "default-chat",
            "reasoner-pro",
            "gpt-4o",
            "claude-3-5-sonnet",
        ]
        self.reasoning_effort = "medium"
        self.permission_preset = permission_preset
        self.plan_mode = False
        self.teamwork_enabled = False
        self.busy_send_mode = "queue"
        self.attachments: list[MthAttachment] = []
        self.todos: list[MthTodoItem] = []
        self.goal = MthGoalState()
        self.queued_messages: list[MthQueuedMessage] = []
        self.context_occupancy = context_occupancy or MthContextOccupancy()
        self.available_files: list[str] = [
            "README.md",
            "pyproject.toml",
            "src/",
            "tests/",
        ]
        self.available_sessions: list[str] = []

        self.classes(
            "w-full max-w-[840px] mx-auto flex flex-col items-center gap-1.5 px-4 pb-2 relative"
        )
        self._build_ui(placeholder, metrics)

    def _build_ui(self, placeholder: str, metrics: MthSessionStats | None) -> None:
        with self:
            # 0. Docks & Inline Autocomplete Popovers anchored above the composer
            self.todo_dock = ui.column().classes("w-full gap-1 empty:hidden")
            self.goal_bar = ui.column().classes("w-full gap-1 empty:hidden")
            self.queue_dock = ui.column().classes("w-full gap-1 empty:hidden")
            self.takeover_slot = ui.column().classes("w-full gap-1 empty:hidden")

            # Floating `/` popover (Add / Commands / Skills)
            self.slash_popover = ui.card().classes(
                "w-full max-w-[460px] self-start mth-elevated rounded-2xl p-2 hidden z-30"
            )
            self._render_slash_popover()

            # Floating `@` reference popover (Workspace files / Sessions)
            self.ref_popover = ui.card().classes(
                "w-full max-w-[420px] self-start mth-elevated rounded-2xl p-2 hidden z-30"
            )
            self._render_ref_popover()

            # 1. Main Composer Capsule Card
            self.card = ui.card().classes(
                "w-full mth-composer-box p-3.5 flex flex-col gap-2 relative"
            )
            with self.card:
                self.attachment_rail = ui.row().classes(
                    "w-full items-center gap-2 empty:hidden pb-1 flex-wrap"
                )
                self._render_attachments()

                with ui.column().classes("w-full gap-1"):
                    self.input = (
                        ui.textarea(placeholder=placeholder)
                        .props("autogrow borderless dense")
                        .classes(
                            "w-full text-sm mth-ink-primary min-h-[44px] max-h-[280px] leading-relaxed resize-none"
                        )
                        .on("input", self._handle_input_change)
                        .on("update:model-value", self._handle_input_change)
                        .on("keydown.enter", self._handle_keydown)
                    )
                    self.hint_label = ui.label("").classes(
                        "text-[11px] mth-font-mono mth-ink-muted italic hidden px-1"
                    )

                # Legacy chip container kept in DOM for filtered command feedback
                self.slash_container = ui.row().classes(
                    "w-full items-center gap-1.5 hidden pb-1 flex-wrap"
                )
                with self.slash_container:
                    for cmd in self.slash_commands:
                        ui.button(
                            cmd,
                            on_click=lambda _, c=cmd: self._select_slash_command(c),
                        ).props("dense flat no-caps size=xs").classes(
                            "mth-font-mono text-[11px] mth-ink-accent mth-recessed rounded-lg px-2"
                        )

                # Single-row Flex-Nowrap Control Row (DSH parity: 2 left, 2 right)
                with ui.row().classes(
                    "w-full items-center justify-between pt-1 flex-nowrap gap-2 min-w-0"
                ):
                    # Left cluster: (+) grouped menu + Permission selector (+ Plan badge when active)
                    with ui.row().classes("items-center gap-1.5 flex-nowrap min-w-0"):
                        with (
                            ui.button(icon="add")
                            .props("dense flat round size=sm")
                            .classes("w-8 h-8 rounded-full mth-btn-neutral shrink-0")
                            .tooltip("Add files, plan mode, or commands")
                        ) as self.add_btn:
                            with ui.menu().classes(
                                "mth-menu-surface p-1.5 min-w-[230px]"
                            ):
                                ui.label("Add").classes(
                                    "text-[11px] font-semibold mth-ink-muted px-2.5 py-1"
                                )
                                ui.menu_item(
                                    "Files & context",
                                    on_click=self._handle_attach_click,
                                ).classes(
                                    "text-xs mth-row-hover px-2.5 py-1.5 rounded-lg"
                                )
                                ui.menu_item(
                                    "Reference file or session (@)",
                                    on_click=self._open_reference_picker,
                                ).classes(
                                    "text-xs mth-row-hover px-2.5 py-1.5 rounded-lg"
                                )
                                ui.menu_item(
                                    "Plan mode",
                                    on_click=self._toggle_plan_mode,
                                ).classes(
                                    "text-xs mth-row-hover px-2.5 py-1.5 rounded-lg"
                                )
                                ui.menu_item(
                                    "Autonomous goal",
                                    on_click=self._open_goal_dialog,
                                ).classes(
                                    "text-xs mth-row-hover px-2.5 py-1.5 rounded-lg"
                                )
                                ui.separator().classes("my-1 opacity-30")
                                ui.label("Commands").classes(
                                    "text-[11px] font-semibold mth-ink-muted px-2.5 py-1"
                                )
                                ui.menu_item(
                                    "Slash commands (/)",
                                    on_click=self._toggle_slash_commands,
                                ).classes(
                                    "text-xs mth-row-hover px-2.5 py-1.5 rounded-lg"
                                )
                                ui.menu_item(
                                    "Compact context (/compact)",
                                    on_click=lambda: self._select_slash_command(
                                        "/compact"
                                    ),
                                ).classes(
                                    "text-xs mth-row-hover px-2.5 py-1.5 rounded-lg"
                                )

                        self._build_permission_dropdown()

                        # Active Plan chip: hidden when inactive, shown cleanly as removable pill when ON
                        self.plan_btn = (
                            ui.button(
                                "Plan",
                                icon="close",
                                on_click=self._toggle_plan_mode,
                            )
                            .props("dense flat no-caps size=xs")
                            .classes(
                                "px-2.5 py-1 rounded-xl text-xs font-medium mth-recessed border whitespace-nowrap shrink-0 "
                                + ("mth-ink-accent" if self.plan_mode else "hidden")
                            )
                            .tooltip("Disable Plan Mode")
                        )

                    # Right cluster: Context meter + Model & Effort + Stop + Ember Send
                    with ui.row().classes("items-center gap-1.5 flex-nowrap shrink-0"):
                        self.context_meter = MthContextMeter(
                            occupancy=self.context_occupancy
                        )
                        self._build_model_popover_button()

                        self.stop_btn = (
                            ui.button(
                                icon="stop",
                                on_click=self.abort,
                            )
                            .props("dense round unelevated size=sm")
                            .style(
                                "background: var(--mg-status-danger-fg); color: var(--mg-surface-canvas);"
                            )
                            .classes("w-8 h-8 hidden shrink-0")
                            .tooltip("Stop generation (Esc)")
                        )

                        self.action_btn = (
                            ui.button(
                                icon="arrow_upward",
                                on_click=self._handle_action_click,
                            )
                            .props("dense round unelevated")
                            .classes(
                                "w-[34px] h-[34px] rounded-full mth-btn-accent flex items-center justify-center shrink-0"
                            )
                            .tooltip("Send (Enter)")
                        )

            # 2. Subtle Dock Strip (Telemetry pills hidden on zero turns)
            with ui.row().classes("w-full items-center justify-start px-1 flex-nowrap"):
                self.stats_pills = MthStatsPills(metrics=metrics)

    def _build_permission_dropdown(self) -> None:
        preset_labels = {
            "auto": "Auto",
            "workspace-write": "Workspace Write",
            "read-only": "Read-Only",
            "full-access": "Full Access",
        }
        current_label = preset_labels.get(self.permission_preset, "Workspace Write")

        with (
            ui.button(current_label, icon="shield")
            .props("dense flat no-caps size=xs")
            .classes(
                "px-2.5 py-1 rounded-xl text-xs font-medium mth-ink-secondary mth-row-hover border mth-border-seam whitespace-nowrap shrink-0"
            ) as self.perm_btn
        ):
            ui.icon("keyboard_arrow_down", size="14px").classes("ml-0.5 mth-ink-muted")
            with ui.menu().classes("mth-menu-surface p-1.5 min-w-[200px]"):
                for val, lbl in preset_labels.items():
                    with ui.menu_item(
                        on_click=lambda _, v=val: self._set_permission(v)
                    ).classes("text-xs mth-row-hover px-3 py-1.5 rounded-lg"):
                        with ui.row().classes(
                            "w-full items-center justify-between gap-2"
                        ):
                            ui.label(lbl).classes(
                                "mth-ink-primary font-medium"
                                if self.permission_preset == val
                                else "mth-ink-secondary"
                            )
                            if self.permission_preset == val:
                                ui.icon("check", size="14px").classes("mth-ink-accent")

    def _build_model_popover_button(self) -> None:
        self.model_btn = (
            ui.button()
            .props("dense flat no-caps size=xs")
            .classes(
                "px-2.5 py-1 rounded-xl text-xs font-medium mth-ink-secondary mth-row-hover border mth-border-seam flex items-center gap-1 whitespace-nowrap shrink-0"
            )
        )
        self._update_model_btn_label()

    def _update_model_btn_label(self) -> None:
        self.model_btn.clear()
        with self.model_btn:
            with ui.row().classes("items-center gap-1.5 flex-nowrap"):
                ui.label(self.current_model).classes(
                    "text-xs mth-font-mono mth-ink-primary"
                )
                if self.reasoning_effort:
                    ui.label(self.reasoning_effort.capitalize()).classes(
                        "text-[11px] mth-ink-muted"
                    )
                ui.icon("keyboard_arrow_down", size="14px").classes("mth-ink-muted")

            # DSH 3-row anchored Model & Effort menu
            with ui.menu().classes("mth-menu-surface p-1.5 min-w-[260px]"):
                # Row 1: Model selector submenu / dialog
                with ui.menu_item().classes(
                    "mth-row-hover rounded-lg px-2.5 py-2 text-xs"
                ):
                    with ui.row().classes("w-full items-center justify-between gap-3"):
                        ui.label("Model").classes("mth-ink-secondary")
                        with ui.row().classes("items-center gap-1"):
                            ui.label(self.current_model).classes(
                                "mth-font-mono mth-ink-primary font-medium"
                            )
                            ui.icon("chevron_right", size="15px").classes(
                                "mth-ink-muted"
                            )
                    with (
                        ui.menu()
                        .props("anchor='top end' self='top start'")
                        .classes("mth-menu-surface p-1.5 min-w-[210px]")
                    ):
                        for m in self.available_models:
                            with ui.menu_item(
                                on_click=lambda _, mdl=m: self._handle_model_selected(
                                    mdl, self.reasoning_effort
                                )
                            ).classes("mth-row-hover rounded-lg px-2.5 py-1.5 text-xs"):
                                with ui.row().classes(
                                    "w-full items-center justify-between gap-2"
                                ):
                                    ui.label(m).classes(
                                        "mth-font-mono mth-ink-primary font-semibold"
                                        if m == self.current_model
                                        else "mth-font-mono mth-ink-secondary"
                                    )
                                    if m == self.current_model:
                                        ui.icon("check", size="14px").classes(
                                            "mth-ink-accent"
                                        )
                        ui.separator().classes("my-1 opacity-30")
                        ui.menu_item(
                            "Browse models...",
                            on_click=self._open_model_dialog,
                        ).classes("mth-row-hover rounded-lg px-2.5 py-1.5 text-xs")

                # Row 2: Effort submenu
                with ui.menu_item().classes(
                    "mth-row-hover rounded-lg px-2.5 py-2 text-xs"
                ):
                    with ui.row().classes("w-full items-center justify-between gap-3"):
                        ui.label("Effort").classes("mth-ink-secondary")
                        with ui.row().classes("items-center gap-1"):
                            ui.label(self.reasoning_effort.capitalize()).classes(
                                "mth-ink-primary font-medium"
                            )
                            ui.icon("chevron_right", size="15px").classes(
                                "mth-ink-muted"
                            )
                    with (
                        ui.menu()
                        .props("anchor='top end' self='top start'")
                        .classes("mth-menu-surface p-1.5 min-w-[160px]")
                    ):
                        for eff in ("low", "medium", "high"):
                            with ui.menu_item(
                                on_click=lambda _, e=eff: self._handle_model_selected(
                                    self.current_model, e
                                )
                            ).classes("mth-row-hover rounded-lg px-2.5 py-1.5 text-xs"):
                                with ui.row().classes(
                                    "w-full items-center justify-between gap-2"
                                ):
                                    ui.label(eff.capitalize()).classes(
                                        "mth-ink-primary"
                                    )
                                    if eff == self.reasoning_effort:
                                        ui.icon("check", size="14px").classes(
                                            "mth-ink-accent"
                                        )

                ui.separator().classes("my-1 opacity-30")

                # Row 3: Enable agent teamwork toggle
                with ui.row().classes(
                    "w-full items-center justify-between px-2.5 py-1.5 text-xs"
                ):
                    ui.label("Enable agent teamwork").classes("mth-ink-primary")
                    sw = ui.switch(
                        value=self.teamwork_enabled,
                        on_change=lambda e: self._set_teamwork(bool(e.value)),
                    ).props("dense color=deep-orange")
                    sw.tooltip("Allow spawning coordinated subagents")

    def _set_teamwork(self, enabled: bool) -> None:
        self.teamwork_enabled = enabled
        if self.on_teamwork_toggle:
            self.on_teamwork_toggle(enabled)

    def _render_slash_popover(self) -> None:
        self.slash_popover.clear()
        with self.slash_popover:
            ui.label("Commands & Skills").classes(
                "text-[11px] font-semibold mth-ink-muted px-2 py-1"
            )
            cmd_map = {c.token: c for c in DEFAULT_COMMANDS}
            for token in self.slash_commands:
                desc = cmd_map[token].description if token in cmd_map else "Run command"
                with (
                    ui.row()
                    .classes(
                        "w-full items-center justify-between px-2.5 py-1.5 rounded-xl mth-row-hover cursor-pointer text-xs"
                    )
                    .on("click", lambda _, t=token: self._select_slash_command(t))
                ):
                    ui.label(token).classes(
                        "mth-font-mono font-semibold mth-ink-accent"
                    )
                    ui.label(desc).classes("mth-ink-secondary text-[11px] truncate")

    def _render_ref_popover(self) -> None:
        self.ref_popover.clear()
        with self.ref_popover:
            ui.label("Workspace files").classes(
                "text-[11px] font-semibold mth-ink-muted px-2 py-1"
            )
            for path in self.available_files[:8]:
                with (
                    ui.row()
                    .classes(
                        "w-full items-center gap-2 px-2.5 py-1.5 rounded-xl mth-row-hover cursor-pointer text-xs"
                    )
                    .on("click", lambda _, p=path: self._insert_reference(p))
                ):
                    ui.icon("description", size="14px").classes("mth-ink-muted")
                    ui.label(f"@{path}").classes("mth-font-mono mth-ink-primary")
            if self.available_sessions:
                ui.label("Sessions").classes(
                    "text-[11px] font-semibold mth-ink-muted px-2 py-1 mt-1"
                )
                for sess in self.available_sessions[:4]:
                    with (
                        ui.row()
                        .classes(
                            "w-full items-center gap-2 px-2.5 py-1.5 rounded-xl mth-row-hover cursor-pointer text-xs"
                        )
                        .on("click", lambda _, s=sess: self._insert_reference(s))
                    ):
                        ui.icon("chat_bubble_outline", size="14px").classes(
                            "mth-ink-muted"
                        )
                        ui.label(f"@{sess}").classes("mth-ink-secondary truncate")

    def _insert_reference(self, token: str) -> None:
        cleaned = token.strip()
        if not cleaned:
            return
        if not cleaned.startswith("@"):
            cleaned = f"@{cleaned}"
        existing = self.input.value or ""
        if existing.endswith("@"):
            existing = existing[:-1]
        self.input.set_value(f"{existing.rstrip()} {cleaned} ".lstrip())
        self.ref_popover.classes(add="hidden")

    def set_autocomplete_sources(
        self, files: list[str] | None = None, sessions: list[str] | None = None
    ) -> None:
        """Update `/` and `@` popover suggestions dynamically."""
        if files is not None:
            self.available_files = list(files)
        if sessions is not None:
            self.available_sessions = list(sessions)
        self._render_ref_popover()

    def set_placeholder(self, text: str) -> None:
        """Update textarea placeholder text dynamically."""
        self.input.props(f"placeholder={text!r}")

    def _open_model_dialog(self) -> None:
        dialog = MthModelSelectDialog(
            current_model=self.current_model,
            available_models=self.available_models,
            reasoning_effort=self.reasoning_effort,
            on_select=self._handle_model_selected,
        )
        dialog.open()

    def _handle_model_selected(self, model: str, effort: str) -> None:
        self.current_model = model
        self.reasoning_effort = effort
        self._update_model_btn_label()
        if self.on_model_change:
            self.on_model_change(model, effort)

    def _set_permission(self, preset: str) -> None:
        self.permission_preset = preset
        preset_labels = {
            "auto": "Auto",
            "workspace-write": "Workspace Write",
            "read-only": "Read-Only",
            "full-access": "Full Access",
        }
        self.perm_btn.text = preset_labels.get(preset, preset)
        if self.on_permission_change:
            self.on_permission_change(preset)

    def _toggle_plan_mode(self) -> None:
        self.plan_mode = not self.plan_mode
        if self.plan_mode:
            self.plan_btn.classes(add="mth-ink-accent", remove="hidden")
        else:
            self.plan_btn.classes(add="hidden", remove="mth-ink-accent")
        if self.on_plan_toggle:
            self.on_plan_toggle(self.plan_mode)

    def _open_command_picker(self) -> None:
        fastpicker = MthCommandFastpicker(on_select=self._handle_command_picker_select)
        fastpicker.open()

    def _handle_command_picker_select(self, cmd: MthCommandItem) -> None:
        self.set_text(f"{cmd.token} ")
        self.input.run_method("focus")

    def _render_attachments(self) -> None:
        self.attachment_rail.clear()
        if not self.attachments:
            return
        with self.attachment_rail:
            for att in self.attachments:
                with ui.row().classes(
                    "items-center gap-1.5 mth-recessed px-2.5 py-1 rounded-xl text-xs"
                ):
                    ui.icon(
                        "image" if att.is_image else "description", size="14px"
                    ).classes("mth-ink-accent" if att.is_image else "mth-ink-muted")
                    ui.label(att.name).classes("mth-ink-primary truncate max-w-[140px]")
                    if att.size_bytes > 0:
                        ui.label(f"({format_tokens(att.size_bytes)}B)").classes(
                            "text-[10px] mth-ink-muted mth-font-mono"
                        )
                    ui.button(
                        icon="close",
                        on_click=lambda _, aid=att.id: self._remove_attachment(aid),
                    ).props("dense flat round size=xs").classes(
                        "mth-ink-muted hover:mth-ink-danger ml-1"
                    )

    def add_attachment(
        self, name: str, size_bytes: int = 0, is_image: bool = False
    ) -> MthAttachment:
        """Add an attachment chip to the composer."""
        att = MthAttachment(
            id=str(uuid.uuid4())[:8],
            name=name,
            size_bytes=size_bytes,
            is_image=is_image,
        )
        self.attachments.append(att)
        self._render_attachments()
        if self.on_attachment_add:
            self.on_attachment_add(att)
        return att

    def _remove_attachment(self, attachment_id: str) -> None:
        for att in list(self.attachments):
            if att.id == attachment_id:
                self.attachments.remove(att)
                break
        self._render_attachments()
        if self.on_attachment_remove:
            self.on_attachment_remove(attachment_id)

    def _handle_attach_click(self) -> None:
        self.add_attachment(
            name="workspace-context.txt", size_bytes=1024, is_image=False
        )

    def _toggle_slash_commands(self) -> None:
        is_hidden = "hidden" in self.slash_popover.classes
        if is_hidden:
            self.slash_popover.classes(remove="hidden")
            self.ref_popover.classes(add="hidden")
        else:
            self.slash_popover.classes(add="hidden")

    def _handle_input_change(self, e: Any) -> None:
        args = getattr(e, "args", None)
        val = args if isinstance(args, str) else (self.input.value or "")
        if val.startswith("/"):
            self.slash_popover.classes(remove="hidden")
            self.slash_container.classes(remove="hidden")
            self.ref_popover.classes(add="hidden")
            if val.startswith("/plan"):
                self.hint_label.text = "[outline steps before tool execution]"
                self.hint_label.classes(remove="hidden")
            elif val.startswith("/goal"):
                self.hint_label.text = "[autonomous objective]"
                self.hint_label.classes(remove="hidden")
            else:
                self.hint_label.classes(add="hidden")
        elif val.endswith("@"):
            self.ref_popover.classes(remove="hidden")
            self.slash_popover.classes(add="hidden")
            self.slash_container.classes(add="hidden")
            self.hint_label.classes(add="hidden")
        else:
            self.slash_popover.classes(add="hidden")
            self.ref_popover.classes(add="hidden")
            self.slash_container.classes(add="hidden")
            self.hint_label.classes(add="hidden")

    def _select_slash_command(self, cmd: str) -> None:
        self.input.set_value(f"{cmd} ")
        self.slash_popover.classes(add="hidden")
        self.slash_container.classes(add="hidden")

    def _handle_keydown(self, e: Any) -> None:
        args = getattr(e, "args", {}) or {}
        ctrl_key = args.get("ctrlKey", False)
        shift_key = args.get("shiftKey", False)
        if not shift_key or ctrl_key:
            self.submit()

    def _handle_action_click(self) -> None:
        if self.is_running:
            self.abort()
        else:
            self.submit()

    def set_text(self, text: str) -> None:
        """Set the input value."""
        self.input.set_value(text)

    def get_text(self) -> str:
        """Return the current input value stripped of trailing whitespace."""
        val = self.input.value or ""
        return val.strip()

    def submit(self) -> None:
        """Submit the current prompt to the turn loop."""
        text = self.get_text()
        if not text and not self.attachments:
            return
        self.input.set_value("")
        self.slash_popover.classes(add="hidden")
        self.ref_popover.classes(add="hidden")
        self.slash_container.classes(add="hidden")
        self.hint_label.classes(add="hidden")
        self.attachments.clear()
        self._render_attachments()
        if self.on_send:
            self.on_send(text)

    def abort(self) -> None:
        """Trigger cooperative cancellation."""
        if self.on_abort:
            self.on_abort()

    def set_running(self, running: bool) -> None:
        """Toggle action button between running (abort) and idle (send)."""
        self.is_running = running
        if running:
            self.action_btn.props("icon=stop").tooltip("Stop (Esc)")
            self.stop_btn.classes(remove="hidden")
        else:
            self.action_btn.props("icon=arrow_upward").tooltip("Send (Enter)")
            self.stop_btn.classes(add="hidden")

    def update_metrics(self, metrics: MthSessionStats) -> None:
        """Forward metric updates to stats pills."""
        self.stats_pills.update_metrics(metrics)

    def update_context_occupancy(self, occupancy: MthContextOccupancy) -> None:
        """Forward context usage updates to the context meter."""
        self.context_occupancy = occupancy
        self.context_meter.set_occupancy(occupancy)

    def matches_slash_command(self, prefix: str) -> list[str]:
        """Filter known slash commands matching input prefix."""
        if not prefix.startswith("/"):
            return []
        prefix_lower = prefix.lower()
        return [
            cmd for cmd in self.slash_commands if cmd.lower().startswith(prefix_lower)
        ]

    def set_busy_send_mode(self, mode: str) -> None:
        """Set busy-Enter send mode ('queue' or 'steer')."""
        self.busy_send_mode = "steer" if mode == "steer" else "queue"

    def set_todos(self, todos: list[MthTodoItem]) -> None:
        """Render the collapsible Todo Dock stacked above the composer."""
        self.todos = list(todos)
        self.todo_dock.clear()
        if not self.todos:
            return
        completed = sum(1 for item in self.todos if item.status == "completed")
        with self.todo_dock:
            with ui.expansion(
                f"Tasks ({completed}/{len(self.todos)})", icon="checklist"
            ).classes("w-full mth-elevated rounded-2xl text-xs"):
                with ui.column().classes("w-full gap-1 px-2 pb-2"):
                    for item in self.todos:
                        dot_color = (
                            "var(--mg-status-pass-fg)"
                            if item.status == "completed"
                            else (
                                "var(--mg-accent-primary)"
                                if item.status == "in_progress"
                                else "var(--mg-border-interactive)"
                            )
                        )
                        text_cls = (
                            "line-through mth-ink-muted"
                            if item.status == "completed"
                            else "mth-ink-primary"
                        )
                        with ui.row().classes("w-full items-center gap-2 py-0.5"):
                            ui.element("div").classes(
                                "w-2 h-2 rounded-full shrink-0"
                            ).style(f"background: {dot_color};")
                            ui.label(item.content).classes(f"text-xs {text_cls}")

    def set_goal(
        self,
        goal: MthGoalState,
        on_toggle_pause: Callable[[], Any] | None = None,
        on_clear: Callable[[], Any] | None = None,
    ) -> None:
        """Render the Goal Bar stacked above the composer when a goal is active."""
        self.goal = goal
        self.goal_bar.clear()
        if not goal.active or not goal.objective:
            return
        with self.goal_bar:
            with (
                ui.row()
                .classes(
                    "w-full items-center justify-between mth-elevated rounded-2xl px-3 py-2 text-xs"
                )
                .style("border-color: var(--mg-accent-primary);")
            ):
                with ui.row().classes("items-center gap-2 overflow-hidden flex-grow"):
                    ui.icon("flag", size="16px").classes("mth-ink-accent shrink-0")
                    ui.label(goal.objective).classes(
                        "mth-ink-primary font-medium truncate"
                    )
                    if goal.round_count > 0:
                        ui.label(f"Round {goal.round_count}").classes(
                            "mth-font-mono text-[10px] mth-recessed px-1.5 py-0.5 rounded mth-ink-accent"
                        )
                with ui.row().classes("items-center gap-1 shrink-0"):
                    if on_toggle_pause:
                        ui.button(
                            "Resume" if goal.paused else "Pause",
                            on_click=on_toggle_pause,
                        ).props("dense flat no-caps size=xs").classes("mth-ink-accent")
                    if on_clear:
                        ui.button(icon="close", on_click=on_clear).props(
                            "dense flat round size=xs"
                        ).classes("mth-ink-muted hover:mth-ink-primary")

    def set_queued_messages(
        self,
        messages: list[MthQueuedMessage],
        on_remove: Callable[[str], Any] | None = None,
    ) -> None:
        """Render the Queue Dock above the composer when messages are queued."""
        self.queued_messages = list(messages)
        self.queue_dock.clear()
        if not self.queued_messages:
            return
        with self.queue_dock:
            with ui.column().classes("w-full mth-elevated rounded-2xl p-2.5 gap-1"):
                ui.label(f"Queued ({len(self.queued_messages)})").classes(
                    "text-[11px] font-semibold mth-ink-muted px-1"
                )
                for msg in self.queued_messages:
                    with ui.row().classes(
                        "w-full items-center justify-between px-2.5 py-1 rounded-xl mth-recessed text-xs"
                    ):
                        ui.label(msg.text).classes("mth-ink-primary truncate flex-grow")
                        if on_remove:
                            ui.button(
                                icon="close",
                                on_click=lambda _, mid=msg.id: on_remove(mid),
                            ).props("dense flat round size=xs").classes(
                                "mth-ink-muted hover:mth-ink-danger"
                            )

    def show_approval(
        self,
        call_id: str,
        tool_name: str,
        reason: str | None = None,
        command_detail: str | None = None,
        on_allow: Callable[[str], Any] | None = None,
        on_reject: Callable[[str], Any] | None = None,
    ) -> MthApprovalPanel:
        """Display an approval takeover card above the composer."""
        self.takeover_slot.clear()
        with self.takeover_slot:
            panel = MthApprovalPanel(
                call_id=call_id,
                tool_name=tool_name,
                reason=reason,
                command_detail=command_detail,
                on_allow=on_allow,
                on_reject=on_reject,
            )
        return panel

    def clear_approval(self) -> None:
        """Dismiss any active composer takeover card."""
        self.takeover_slot.clear()

    def show_plan_review(
        self,
        title: str,
        summary: str,
        *,
        on_view_full: Callable[[], Any] | None = None,
        on_approve: Callable[[], Any] | None = None,
        on_request_changes: Callable[[], Any] | None = None,
    ) -> None:
        """Display DSH-parity Plan Review composer takeover card."""
        self.takeover_slot.clear()
        with self.takeover_slot:
            with (
                ui.card()
                .classes("w-full mth-elevated rounded-2xl p-3.5 gap-2")
                .style("border-color: var(--mg-accent-primary);")
            ):
                with ui.row().classes("w-full items-center justify-between"):
                    with ui.row().classes("items-center gap-2"):
                        ui.element("div").classes(
                            "w-2 h-2 rounded-full animate-pulse"
                        ).style("background: var(--mg-accent-primary);")
                        ui.label("Plan review").classes(
                            "text-xs font-semibold mth-ink-accent"
                        )
                    if on_view_full is not None:
                        ui.button("View full plan", on_click=on_view_full).props(
                            "dense flat no-caps size=xs"
                        ).classes("text-xs mth-ink-accent")
                ui.label(title).classes("text-sm font-semibold mth-ink-primary")
                ui.label(summary).classes("text-xs mth-ink-secondary line-clamp-2")
                with ui.row().classes("w-full justify-end gap-2 pt-1"):
                    ui.button(
                        "Request changes",
                        on_click=lambda: self._settle_plan(on_request_changes),
                    ).props("dense flat no-caps size=sm").classes(
                        "mth-btn-neutral px-3"
                    )
                    ui.button(
                        "Approve",
                        on_click=lambda: self._settle_plan(on_approve),
                    ).props("dense unelevated no-caps size=sm").classes(
                        "mth-btn-accent px-4"
                    )

    def _settle_plan(self, callback: Callable[[], Any] | None) -> None:
        self.takeover_slot.clear()
        if callback is not None:
            callback()

    def _open_reference_picker(self) -> None:
        """Open searchable @-reference dialog to insert a file or session reference."""
        refs = [f"@{p}" for p in self.available_files[:6]]
        with (
            ui.dialog() as dialog,
            ui.card().classes("w-[380px] mth-elevated p-4 rounded-2xl gap-3"),
        ):
            with ui.row().classes(
                "w-full items-center justify-between pb-1 border-b mth-border-seam"
            ):
                ui.label("Insert @ Reference").classes(
                    "text-sm font-semibold mth-ink-primary"
                )
                ui.button(icon="close", on_click=dialog.close).props(
                    "dense flat round size=xs"
                ).classes("mth-ink-muted")

            ref_input = (
                ui.input(placeholder="Type path or choose below...")
                .props("dense outlined autofocus")
                .classes("w-full text-xs mth-font-mono")
            )

            def _insert(token: str) -> None:
                self._insert_reference(token)
                dialog.close()

            with ui.column().classes("w-full gap-1"):
                for ref in refs:
                    with (
                        ui.row()
                        .classes(
                            "w-full items-center gap-2 px-2.5 py-1.5 rounded-xl mth-row-hover cursor-pointer text-xs mth-font-mono mth-ink-accent"
                        )
                        .on("click", lambda _, r=ref: _insert(r))
                    ):
                        ui.icon("alternate_email", size="14px")
                        ui.label(ref)

            with ui.row().classes("w-full justify-end gap-2 pt-1"):
                ui.button("Cancel", on_click=dialog.close).props(
                    "dense flat no-caps size=sm"
                ).classes("mth-ink-secondary")
                ui.button(
                    "Insert",
                    on_click=lambda: _insert(str(ref_input.value or "")),
                ).props("dense unelevated no-caps size=sm").classes(
                    "mth-btn-accent px-4"
                )
        dialog.open()

    def _open_goal_dialog(self) -> None:
        """Open inline Goal editor dialog to set or update the autonomous goal."""
        with (
            ui.dialog() as dialog,
            ui.card().classes("w-[420px] mth-elevated p-4 rounded-2xl gap-3"),
        ):
            with ui.row().classes(
                "w-full items-center justify-between pb-1 border-b mth-border-seam"
            ):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("flag", size="18px").classes("mth-ink-accent")
                    ui.label("Set Autonomous Goal").classes(
                        "text-sm font-semibold mth-ink-primary"
                    )
                ui.button(icon="close", on_click=dialog.close).props(
                    "dense flat round size=xs"
                ).classes("mth-ink-muted")

            goal_input = (
                ui.input(
                    placeholder="Describe the objective to pursue until complete...",
                    value=self.goal.objective,
                )
                .props("dense outlined autofocus")
                .classes("w-full text-xs")
            )

            def _save() -> None:
                obj = str(goal_input.value or "").strip()
                if obj:
                    self.set_goal(
                        MthGoalState(objective=obj, active=True, round_count=1),
                        on_toggle_pause=self._toggle_goal_pause,
                        on_clear=lambda: self.set_goal(MthGoalState()),
                    )
                dialog.close()

            with ui.row().classes("w-full justify-end gap-2"):
                ui.button("Cancel", on_click=dialog.close).props(
                    "dense flat no-caps size=sm"
                ).classes("mth-ink-secondary")
                ui.button("Set Goal", on_click=_save).props(
                    "dense unelevated no-caps size=sm"
                ).classes("mth-btn-accent px-4")
        dialog.open()

    def _toggle_goal_pause(self) -> None:
        self.set_goal(
            MthGoalState(
                objective=self.goal.objective,
                active=self.goal.active,
                paused=not self.goal.paused,
                round_count=self.goal.round_count,
            ),
            on_toggle_pause=self._toggle_goal_pause,
            on_clear=lambda: self.set_goal(MthGoalState()),
        )
