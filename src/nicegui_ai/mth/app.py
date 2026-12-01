"""Full application shell for Magitech Harness (MTH) in NiceGUI."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nicegui import ui

from .composer import MthComposer
from .inspector_drawer import MthInspectorDrawer
from .session_drawer import MthSessionDrawer
from .state import (
    MthAppState,
    MthDeliverableItem,
    MthDiffItem,
    MthJobItem,
    MthTodoItem,
    MthTrajectoryEntry,
    ToolExecutionStatus,
)
from .theme import apply_font_sizes, apply_theme_mode, setup_mth_theme
from .timeline import MthTimeline, MthTrajectoryView


class MthSessionPanel(ui.element):
    """Dockable right-gutter Session Panel (Environment, Subagents, Shared Tasks, Jobs)."""

    def __init__(
        self,
        state: MthAppState,
        on_close: Callable[[], Any] | None = None,
        on_kill_job: Callable[[str], Any] | None = None,
    ) -> None:
        super().__init__("aside")
        self.state = state
        self.on_close = on_close
        self.on_kill_job = on_kill_job
        self.classes(
            "w-72 h-full bg-[#0d0f15] border-l border-[#232736] flex flex-col shrink-0 overflow-hidden"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            with ui.row().classes(
                "w-full h-11 items-center justify-between px-3 bg-[#11131a] border-b border-[#232736] shrink-0"
            ):
                with ui.row().classes("items-center gap-1.5"):
                    ui.icon("dashboard", size="16px").classes("text-blue-400")
                    ui.label("Session Panel").classes(
                        "text-xs font-semibold text-white"
                    )
                ui.button(icon="close", on_click=self._handle_close).props(
                    "dense flat round size=xs"
                ).classes("text-slate-400 hover:text-white")

            with ui.scroll_area().classes("w-full flex-grow p-3"):
                with ui.column().classes("w-full gap-3"):
                    # 1. Environment (always first)
                    with ui.column().classes(
                        "w-full bg-[#11131a] border border-[#232736] rounded-xl p-2.5 gap-1"
                    ):
                        ui.label("ENVIRONMENT").classes(
                            "text-[10px] font-mono font-semibold text-slate-500 uppercase"
                        )
                        with ui.row().classes("items-center gap-1.5 overflow-hidden"):
                            ui.icon("folder_open", size="14px").classes(
                                "text-amber-400 shrink-0"
                            )
                            ui.label(self.state.workspace_root).classes(
                                "font-mono text-xs text-slate-300 truncate"
                            )

                    # 2. Subagents
                    with ui.column().classes(
                        "w-full bg-[#11131a] border border-[#232736] rounded-xl p-2.5 gap-1.5"
                    ):
                        with ui.row().classes("w-full items-center justify-between"):
                            ui.label("SUBAGENTS").classes(
                                "text-[10px] font-mono font-semibold text-slate-500 uppercase"
                            )
                            ui.badge(
                                str(len(self.state.subagents)), color="dark"
                            ).classes("text-[9px] font-mono")
                        if not self.state.subagents:
                            ui.label("No active subagents").classes(
                                "text-[11px] text-slate-500 font-mono"
                            )
                        else:
                            for sub in self.state.subagents[:5]:
                                dot = (
                                    "bg-blue-400 animate-pulse"
                                    if sub.status == "running"
                                    else "bg-emerald-400"
                                )
                                with ui.row().classes(
                                    "w-full items-center justify-between text-xs"
                                ):
                                    with ui.row().classes(
                                        "items-center gap-1.5 overflow-hidden"
                                    ):
                                        ui.element("div").classes(
                                            f"w-2 h-2 rounded-full {dot} shrink-0"
                                        )
                                        ui.label(sub.title).classes(
                                            "text-slate-200 truncate"
                                        )
                                    ui.label(f"{sub.duration_s:.0f}s").classes(
                                        "font-mono text-[10px] text-slate-500"
                                    )

                    # 3. Shared Tasks
                    with ui.column().classes(
                        "w-full bg-[#11131a] border border-[#232736] rounded-xl p-2.5 gap-1.5"
                    ):
                        with ui.row().classes("w-full items-center justify-between"):
                            ui.label("SHARED TASKS").classes(
                                "text-[10px] font-mono font-semibold text-slate-500 uppercase"
                            )
                            ui.badge(
                                str(len(self.state.shared_tasks)), color="dark"
                            ).classes("text-[9px] font-mono")
                        if not self.state.shared_tasks:
                            ui.label("No shared tasks").classes(
                                "text-[11px] text-slate-500 font-mono"
                            )
                        else:
                            for task in self.state.shared_tasks[:5]:
                                with ui.row().classes(
                                    "w-full items-center justify-between text-xs"
                                ):
                                    ui.label(task.title).classes(
                                        "text-slate-200 truncate"
                                    )
                                    ui.badge(task.status, color="dark").classes(
                                        "text-[9px] font-mono"
                                    )

                    # 4. Background Jobs
                    with ui.column().classes(
                        "w-full bg-[#11131a] border border-[#232736] rounded-xl p-2.5 gap-1.5"
                    ):
                        with ui.row().classes("w-full items-center justify-between"):
                            ui.label("BACKGROUND JOBS").classes(
                                "text-[10px] font-mono font-semibold text-slate-500 uppercase"
                            )
                            ui.badge(str(len(self.state.jobs)), color="dark").classes(
                                "text-[9px] font-mono"
                            )
                        if not self.state.jobs:
                            ui.label("No background jobs").classes(
                                "text-[11px] text-slate-500 font-mono"
                            )
                        else:
                            for job in self.state.jobs[:5]:
                                with ui.row().classes(
                                    "w-full items-center justify-between text-xs gap-1"
                                ):
                                    ui.label(job.command or job.job_id).classes(
                                        "font-mono text-slate-200 truncate flex-grow"
                                    )
                                    if job.status == "running" and self.on_kill_job:
                                        kill_cb = self.on_kill_job
                                        ui.button(
                                            "Stop",
                                            on_click=lambda _, jid=job.job_id, cb=kill_cb: (
                                                cb(jid)
                                            ),
                                            color="negative",
                                        ).props("dense flat no-caps size=xs").classes(
                                            "text-[10px]"
                                        )

    def refresh(self) -> None:
        """Rebuild panel contents from current state."""
        self._build_ui()

    def _handle_close(self) -> None:
        if self.on_close:
            self.on_close()


class MthApp(ui.element):
    """Complete 1:1 Magitech Harness 3-Column Shell Frame in Python & NiceGUI."""

    def __init__(
        self,
        state: MthAppState | None = None,
        on_send_prompt: Callable[[str], Any] | None = None,
        on_abort_turn: Callable[[], Any] | None = None,
        on_run_terminal_command: Callable[[str], Any] | None = None,
        on_open_settings: Callable[[], Any] | None = None,
        on_open_shortcuts: Callable[[], Any] | None = None,
        on_navigate: Callable[[str], Any] | None = None,
        on_select_session: Callable[[str], Any] | None = None,
        on_new_session: Callable[[str], Any] | None = None,
        on_fork_session: Callable[[str], Any] | None = None,
        on_delete_session: Callable[[str], Any] | None = None,
        on_kill_job: Callable[[str], Any] | None = None,
        on_refresh_jobs: Callable[[], Any] | None = None,
        on_model_change: Callable[[str, str], Any] | None = None,
        on_permission_change: Callable[[str], Any] | None = None,
        on_plan_toggle: Callable[[bool], Any] | None = None,
        on_feedback: Callable[[str, str], Any] | None = None,
    ) -> None:
        super().__init__("div")
        self.state = state or MthAppState()
        self.on_send_prompt = on_send_prompt
        self.on_abort_turn = on_abort_turn
        self.on_run_terminal_command = on_run_terminal_command
        self.on_open_settings = on_open_settings
        self.on_open_shortcuts = on_open_shortcuts
        self.on_navigate = on_navigate
        self.on_select_session = on_select_session
        self.on_new_session = on_new_session
        self.on_fork_session = on_fork_session
        self.on_delete_session = on_delete_session
        self.on_kill_job = on_kill_job
        self.on_refresh_jobs = on_refresh_jobs
        self.on_model_change = on_model_change
        self.on_permission_change = on_permission_change
        self.on_plan_toggle = on_plan_toggle
        self.on_feedback = on_feedback

        self.classes("w-full h-screen overflow-hidden flex flex-col bg-[#090a0f]")
        setup_mth_theme(self.state.theme_mode)
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            # 1. Top Bar (Conversation Header)
            with ui.row().classes(
                "w-full h-12 bg-[#11131a] border-b border-[#232736] px-3 flex items-center justify-between z-10 shrink-0"
            ):
                with ui.row().classes("items-center gap-2"):
                    self.sidebar_toggle_btn = (
                        ui.button(
                            icon="menu",
                            on_click=self.toggle_sidebar,
                        )
                        .props("dense flat round size=sm")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with self.sidebar_toggle_btn:
                        ui.tooltip("Toggle sidebar rail (Ctrl+B)").classes("text-xs")

                    ui.icon("terminal", size="sm").classes("text-[#3b82f6]")
                    ui.label("Magitech Harness").classes(
                        "font-semibold text-sm tracking-wide text-slate-100"
                    )
                    ui.badge(self.state.active_profile, color="blue-9").classes(
                        "font-mono text-[10px] uppercase"
                    )

                # Center: Active session title + Chat | Trajectory view switcher
                with ui.row().classes("items-center gap-3"):
                    active_sess = self.state.get_active_session()
                    self.title_label = ui.label(
                        active_sess.title if active_sess else "Magitech Session"
                    ).classes("text-xs font-medium text-slate-300 truncate max-w-sm")

                    self.view_tabs_row = ui.row().classes(
                        "items-center gap-0.5 bg-[#0b0d13] border border-[#232736] rounded-lg p-0.5"
                    )
                    with self.view_tabs_row:
                        self.chat_tab_btn = (
                            ui.button(
                                "Chat",
                                on_click=lambda: self.set_active_view("chat"),
                            )
                            .props("dense flat no-caps size=xs")
                            .classes(
                                "px-2.5 py-0.5 rounded-md text-xs font-medium bg-[#1c202e] text-slate-100"
                            )
                        )
                        self.trajectory_tab_btn = (
                            ui.button(
                                "Trajectory",
                                on_click=lambda: self.set_active_view("trajectory"),
                            )
                            .props("dense flat no-caps size=xs")
                            .classes(
                                "px-2.5 py-0.5 rounded-md text-xs font-medium text-slate-400 hover:text-white"
                            )
                        )
                    self.view_tabs_row.set_visibility(self.state.coding_tools)

                # Right cluster: Profile Selector + Session Panel + Inspector Toggle
                with ui.row().classes("items-center gap-2"):
                    ui.label("Profile:").classes("text-xs text-slate-400 font-mono")
                    self.profile_select = (
                        ui.select(
                            options=self.state.profiles,
                            value=self.state.active_profile,
                            on_change=lambda e: self._handle_profile_change(e.value),
                        )
                        .props("dense borderless options-dense")
                        .classes("text-xs font-mono text-slate-200")
                    )

                    self.session_panel_btn = (
                        ui.button(
                            icon="dashboard",
                            on_click=self.toggle_session_panel,
                        )
                        .props("dense flat round size=sm")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with self.session_panel_btn:
                        ui.tooltip(
                            "Toggle session panel (environment, subagents, tasks, jobs)"
                        ).classes("text-xs")

                    self.inspector_toggle_btn = (
                        ui.button(
                            icon="vertical_split",
                            on_click=self.toggle_inspector,
                        )
                        .props("dense flat round size=sm")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with self.inspector_toggle_btn:
                        ui.tooltip(
                            "Toggle right inspector (diff, files, terminal, jobs)"
                        ).classes("text-xs")

                    # Conversation Header More (...) Menu
                    with (
                        ui.button(icon="more_horiz")
                        .props("dense flat round size=sm")
                        .classes("text-slate-400 hover:text-white")
                        .tooltip("More options")
                    ) as self.more_menu_btn:
                        with ui.menu().classes(
                            "bg-[#141722] border border-[#262c3d] p-1.5 rounded-xl shadow-2xl min-w-[200px]"
                        ):
                            ui.menu_item(
                                "Toggle Light / Dark Theme",
                                on_click=self.toggle_theme,
                            ).classes(
                                "text-xs text-slate-200 hover:bg-[#1f2535] px-2.5 py-1.5 rounded-lg"
                            )
                            ui.menu_item(
                                "Toggle Coding Tools",
                                on_click=lambda: self.apply_settings(
                                    coding_tools=not self.state.coding_tools
                                ),
                            ).classes(
                                "text-xs text-slate-200 hover:bg-[#1f2535] px-2.5 py-1.5 rounded-lg"
                            )
                            if self.on_navigate is not None:
                                nav_cb = self.on_navigate
                                ui.separator().classes("bg-[#232736] my-1")
                                ui.menu_item(
                                    "Share Session (Liveshare)",
                                    on_click=lambda cb=nav_cb: cb("liveshare"),
                                ).classes(
                                    "text-xs text-slate-200 hover:bg-[#1f2535] px-2.5 py-1.5 rounded-lg"
                                )
                                ui.menu_item(
                                    "Plugins & Marketplace",
                                    on_click=lambda cb=nav_cb: cb("plugins"),
                                ).classes(
                                    "text-xs text-slate-200 hover:bg-[#1f2535] px-2.5 py-1.5 rounded-lg"
                                )
                            ui.separator().classes("bg-[#232736] my-1")
                            if self.on_open_shortcuts is not None:
                                sc_cb = self.on_open_shortcuts
                                ui.menu_item(
                                    "Keyboard Shortcuts (Ctrl+/)",
                                    on_click=sc_cb,
                                ).classes(
                                    "text-xs text-slate-200 hover:bg-[#1f2535] px-2.5 py-1.5 rounded-lg"
                                )
                            if self.on_open_settings is not None:
                                st_cb = self.on_open_settings
                                ui.menu_item(
                                    "Settings (Ctrl+,)",
                                    on_click=st_cb,
                                ).classes(
                                    "text-xs text-slate-200 hover:bg-[#1f2535] px-2.5 py-1.5 rounded-lg"
                                )

            # 2. 3-Column Shell Frame (Sidebar | Center Main | Session Panel | Right Inspector)
            with ui.row().classes("w-full flex-grow overflow-hidden flex-nowrap"):
                # Left Column: Session Drawer (Rail or Drawer)
                self.session_drawer = MthSessionDrawer(
                    sessions=self.state.sessions,
                    active_session_id=self.state.active_session_id,
                    collapsed=self.state.sidebar_collapsed,
                    on_select_session=self._handle_session_select,
                    on_new_session=self._handle_new_session,
                    on_pin_session=self._handle_pin_session,
                    on_rename_session=self._handle_rename_session,
                    on_fork_session=self._handle_fork_session,
                    on_archive_session=self._handle_archive_session,
                    on_delete_session=self._handle_delete_session,
                    on_toggle_collapsed=self._handle_sidebar_toggle,
                    on_open_settings=self.on_open_settings,
                    on_open_shortcuts=self.on_open_shortcuts,
                    on_navigate=self.on_navigate,
                    connection_status=self.state.connection_status,
                )

                # Center Column: Timeline / Trajectory + Floating Composer Dock
                with ui.column().classes(
                    "flex-grow h-full relative overflow-hidden flex flex-col justify-between min-w-0"
                ):
                    self.timeline = MthTimeline(
                        on_fork_turn=self._handle_fork_turn,
                        on_edit_prompt=self._handle_edit_prompt,
                        on_feedback=self.on_feedback,
                        on_open_deliverable=self._handle_open_deliverable,
                        on_starter_prompt=self._handle_send,
                        workspace_name=self.state.workspace_root,
                    )
                    self.trajectory_view = MthTrajectoryView()
                    self.trajectory_view.set_visibility(False)

                    # Anchored Composer Dock with Stats Pills and Context Meter
                    with ui.column().classes(
                        "w-full max-w-3xl mx-auto p-4 z-10 shrink-0"
                    ):
                        self.composer = MthComposer(
                            on_send=self._handle_send,
                            on_abort=self._handle_abort,
                            on_model_change=self._handle_model_change,
                            on_permission_change=self._handle_permission_change,
                            on_plan_toggle=self._handle_plan_toggle,
                            metrics=self.state.metrics,
                            current_model=self.state.current_model,
                            available_models=self.state.available_models,
                            permission_preset=self.state.permission_preset,
                            context_occupancy=self.state.context_occupancy,
                        )

                # Optional Dockable Session Panel
                self.session_panel = MthSessionPanel(
                    state=self.state,
                    on_close=self.toggle_session_panel,
                    on_kill_job=self.on_kill_job,
                )
                self.session_panel.set_visibility(self.state.session_panel_open)

                # Right Column: Inspector Track (Document/Diff Preview, Files, Terminal, Jobs)
                self.inspector_drawer = MthInspectorDrawer(
                    workspace_root=self.state.workspace_root,
                    active_diff=self.state.active_diff,
                    on_close=self.toggle_inspector,
                    on_file_select=self._handle_file_select,
                    on_run_command=self.on_run_terminal_command,
                    on_kill_job=self.on_kill_job,
                    on_refresh_jobs=self.on_refresh_jobs,
                )
                self.inspector_drawer.set_visibility(self.state.inspector_open)

    def set_active_view(self, view: str) -> None:
        """Switch center view between 'chat' and 'trajectory'."""
        self.state.active_view = "trajectory" if view == "trajectory" else "chat"
        is_chat = self.state.active_view == "chat"
        self.timeline.set_visibility(is_chat)
        self.trajectory_view.set_visibility(not is_chat)
        active_cls = (
            "px-2.5 py-0.5 rounded-md text-xs font-medium bg-[#1c202e] text-slate-100"
        )
        inactive_cls = "px-2.5 py-0.5 rounded-md text-xs font-medium text-slate-400 hover:text-white"
        self.chat_tab_btn.classes(replace=active_cls if is_chat else inactive_cls)
        self.trajectory_tab_btn.classes(replace=inactive_cls if is_chat else active_cls)

    def apply_settings(
        self,
        *,
        theme_mode: str | None = None,
        text_font_size: int | None = None,
        code_font_size: int | None = None,
        terminal_font_size: int | None = None,
        work_details_mode: str | None = None,
        busy_send_mode: str | None = None,
        performance_mode: str | None = None,
        coding_tools: bool | None = None,
    ) -> None:
        """Apply DSH-parity UI/UX settings live to the running shell."""
        if theme_mode is not None:
            self.state.theme_mode = theme_mode
            apply_theme_mode(theme_mode)
        if text_font_size is not None:
            self.state.text_font_size = text_font_size
        if code_font_size is not None:
            self.state.code_font_size = code_font_size
        if terminal_font_size is not None:
            self.state.terminal_font_size = terminal_font_size
        if any(
            v is not None for v in (text_font_size, code_font_size, terminal_font_size)
        ):
            apply_font_sizes(
                self.state.text_font_size,
                self.state.code_font_size,
                self.state.terminal_font_size,
            )
        if work_details_mode is not None:
            self.state.work_details_mode = work_details_mode
        if busy_send_mode is not None:
            self.state.busy_send_mode = busy_send_mode
            self.composer.set_busy_send_mode(busy_send_mode)
        if performance_mode is not None:
            self.state.performance_mode = performance_mode
        if coding_tools is not None:
            self.state.coding_tools = coding_tools
            self.view_tabs_row.set_visibility(coding_tools)
            if not coding_tools and self.state.active_view == "trajectory":
                self.set_active_view("chat")

    def apply_ui_event(
        self, kind: str, payload: dict[str, Any], raw: dict[str, Any]
    ) -> None:
        """Ingest one normalized UI event into timeline, trajectory, and docks."""
        seq = int(raw.get("seq", 0))
        entry = MthTrajectoryEntry(
            seq=seq,
            kind=kind,
            title=str(
                payload.get("name") or payload.get("reason") or raw.get("type", kind)
            ),
            payload=dict(raw.get("payload", payload)),
        )
        sess = self.state.get_active_session()
        if sess is not None:
            sess.trajectory.append(entry)
        self.trajectory_view.add_entry(entry)

        turn = self.state.get_active_turn()
        if turn is None:
            turn = self.state.add_turn("(session stream)")
            self.timeline.render_turn(turn)

        if kind == "text-delta":
            delta = str(payload.get("delta", ""))
            if delta:
                self.timeline.append_assistant_text(turn.turn_id, delta)
        elif kind == "reasoning-delta":
            delta = str(payload.get("delta", ""))
            if delta:
                self.timeline.append_reasoning(turn.turn_id, delta)
        elif kind == "tool-call":
            call_id = str(payload.get("callId", "")) or f"call-{seq}"
            name = str(payload.get("name", "tool"))
            raw_payload = raw.get("payload", {})
            args = raw_payload.get("args", {}) if isinstance(raw_payload, dict) else {}
            if not isinstance(args, dict):
                args = {}
            tool = self.state.add_tool_call(turn.turn_id, call_id, name, args)
            self.timeline.add_tool_call(turn.turn_id, tool)
            if name == "todo_write" and isinstance(args.get("todos"), list):
                items = [
                    MthTodoItem(
                        id=str(t.get("id", idx)),
                        content=str(t.get("content", "")),
                        status=str(t.get("status", "pending")),
                    )
                    for idx, t in enumerate(args["todos"])
                    if isinstance(t, dict)
                ]
                self.state.todos = items
                self.composer.set_todos(items)
        elif kind == "tool-result":
            call_id = str(payload.get("callId", ""))
            content = str(payload.get("content", ""))
            raw_payload = raw.get("payload", {})
            is_err = (
                bool(raw_payload.get("isError"))
                if isinstance(raw_payload, dict)
                else False
            )
            status = (
                ToolExecutionStatus.FAILED if is_err else ToolExecutionStatus.COMPLETED
            )
            self.state.resolve_tool_call(call_id, content, status)
            self.timeline.resolve_tool_call(call_id, content, status)
        elif kind == "turn-end":
            self.composer.set_running(False)
            self.timeline.stop_running_tail()
            self.timeline.set_reasoning_running(turn.turn_id, False)
            self.state.metrics.turns += 1
            self.composer.update_metrics(self.state.metrics)

    def sync_sessions(self) -> None:
        """Synchronize session drawer and header with current state."""
        self.session_drawer.sessions = self.state.sessions
        self.session_drawer.active_session_id = self.state.active_session_id
        self.session_drawer._render_sessions()
        active = self.state.get_active_session()
        self.title_label.set_text(active.title if active else "Magitech Session")

    def update_jobs(self, jobs: list[MthJobItem]) -> None:
        """Update background jobs in both Session Panel and Right Inspector."""
        self.state.jobs = list(jobs)
        self.inspector_drawer.update_jobs(self.state.jobs)
        self.session_panel.refresh()

    def toggle_theme(self) -> str:
        """Toggle between light and dark theme modes."""
        next_mode = "light" if self.state.theme_mode == "dark" else "dark"
        self.apply_settings(theme_mode=next_mode)
        return next_mode

    def toggle_sidebar(self) -> None:
        """Toggle left sidebar between collapsed rail and expanded drawer."""
        self.session_drawer.toggle()

    def _handle_sidebar_toggle(self, collapsed: bool) -> None:
        self.state.sidebar_collapsed = collapsed

    def toggle_inspector(self) -> None:
        """Toggle right inspector panel visibility."""
        is_open = self.state.toggle_inspector()
        self.inspector_drawer.set_visibility(is_open)

    def toggle_session_panel(self) -> None:
        """Toggle right-gutter session panel visibility."""
        is_open = self.state.toggle_session_panel()
        self.session_panel.refresh()
        self.session_panel.set_visibility(is_open)

    def show_diff(self, diff_item: MthDiffItem) -> None:
        """Open inspector and display a unified diff."""
        self.state.set_active_diff(diff_item)
        self.inspector_drawer.show_diff(diff_item)
        self.inspector_drawer.set_visibility(True)

    def _handle_open_deliverable(self, item: MthDeliverableItem) -> None:
        self.show_diff(
            MthDiffItem(
                file_path=item.file_path,
                diff_text=item.diff_text,
                added_lines=item.added_lines,
                removed_lines=item.removed_lines,
            )
        )

    def _handle_model_change(self, model: str, effort: str) -> None:
        self.state.set_model(model)
        self.state.set_reasoning_effort(effort)
        if self.on_model_change:
            self.on_model_change(model, effort)

    def _handle_permission_change(self, preset: str) -> None:
        self.state.set_permission_preset(preset)
        if self.on_permission_change:
            self.on_permission_change(preset)

    def _handle_plan_toggle(self, plan_mode: bool) -> None:
        self.state.plan_mode = plan_mode
        if self.on_plan_toggle:
            self.on_plan_toggle(plan_mode)

    def _handle_profile_change(self, new_profile: str) -> None:
        self.state.active_profile = new_profile

    def _handle_session_select(self, session_id: str) -> None:
        self.state.active_session_id = session_id
        sess = self.state.get_active_session()
        if sess:
            sess.unread = False
            self.title_label.set_text(sess.title)
            self.timeline.render_session(sess)
            self.trajectory_view.set_entries(sess.trajectory)
        if self.on_select_session:
            self.on_select_session(session_id)

    def _handle_new_session(self, workspace: str = "default") -> None:
        new_sess = self.state.create_session(workspace=workspace)
        self.session_drawer.sessions = self.state.sessions
        self.session_drawer.active_session_id = new_sess.id
        self.session_drawer.active_workspace = new_sess.workspace
        self.session_drawer._render_sessions()
        self.title_label.set_text(new_sess.title)
        self.timeline.render_session(new_sess)
        self.trajectory_view.set_entries(new_sess.trajectory)
        if self.on_new_session:
            self.on_new_session(workspace)

    def _handle_pin_session(self, session_id: str) -> None:
        self.state.pin_session(session_id)

    def _handle_rename_session(self, session_id: str, new_title: str) -> None:
        self.state.rename_session(session_id, new_title)
        if self.state.active_session_id == session_id:
            self.title_label.set_text(new_title)

    def _handle_fork_session(self, session_id: str) -> None:
        forked = self.state.fork_session(session_id)
        if forked:
            self.session_drawer.sessions = self.state.sessions
            self.session_drawer.active_session_id = forked.id
            self.session_drawer._render_sessions()
            self.title_label.set_text(forked.title)
            self.timeline.render_session(forked)
            self.trajectory_view.set_entries(forked.trajectory)
        if self.on_fork_session:
            self.on_fork_session(session_id)

    def _handle_archive_session(self, session_id: str) -> None:
        self.state.archive_session(session_id)

    def _handle_delete_session(self, session_id: str) -> None:
        self.state.delete_session(session_id)
        self.session_drawer.sessions = self.state.sessions
        self.session_drawer.active_session_id = self.state.active_session_id
        self.session_drawer._render_sessions()
        active = self.state.get_active_session()
        self.title_label.set_text(active.title if active else "Magitech Session")
        self.timeline.render_session(active)
        self.trajectory_view.set_entries(active.trajectory if active else [])
        if self.on_delete_session:
            self.on_delete_session(session_id)

    def _handle_file_select(self, file_path: str) -> None:
        self.inspector_drawer.show_file(file_path)

    def _handle_send(self, text: str) -> None:
        turn = self.state.add_turn(text)
        turn.is_deliberating = True
        self.timeline.render_turn(turn)
        self.timeline.start_running_tail("Thinking...")
        self.composer.set_running(True)
        if self.on_send_prompt:
            self.on_send_prompt(text)

    def _handle_abort(self) -> None:
        self.composer.set_running(False)
        self.timeline.stop_running_tail()
        active_turn = self.state.get_active_turn()
        if active_turn:
            self.timeline.set_reasoning_running(active_turn.turn_id, False)
        if self.on_abort_turn:
            self.on_abort_turn()

    def _handle_fork_turn(self, turn_id: str) -> None:
        """Fork active session at a specific historical turn."""
        sess = self.state.get_active_session()
        if sess:
            forked = self.state.create_session(
                title=f"Branch of {sess.title}", workspace=sess.workspace
            )
            for t in sess.turns:
                forked.turns.append(t)
                if t.turn_id == turn_id:
                    break
            self.session_drawer.sessions = self.state.sessions
            self.session_drawer.active_session_id = forked.id
            self.session_drawer._render_sessions()
            self.title_label.set_text(forked.title)
            self.timeline.render_session(forked)

    def _handle_edit_prompt(self, text: str) -> None:
        """Set user text back into composer for editing and retrying."""
        self.composer.set_text(text)


def register_mth_routes(prefix: str = "") -> None:
    """Register the MTH page route on the active NiceGUI app."""
    route_path = prefix or "/"

    @ui.page(route_path)
    def _mth_route() -> None:
        setup_mth_theme()
        MthApp()


def main() -> None:
    """Launch the standalone Magitech Harness Desktop & Web UI server."""
    register_mth_routes("/")
    ui.run(
        title="Magitech Harness",
        port=8080,
        dark=True,
        reload=False,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
