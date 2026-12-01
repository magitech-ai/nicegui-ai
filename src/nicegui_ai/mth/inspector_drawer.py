"""Right Inspector Drawer supporting Document/Diff Preview, Workspace Files, Terminal, and Jobs."""

from __future__ import annotations

import difflib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from nicegui import core, ui

from .state import MthDiffItem, MthJobItem


class MthDiffPreview(ui.column):
    """Unified file diff and document code/Markdown viewer with DSH Guide empty state."""

    def __init__(
        self,
        diff_item: MthDiffItem | None = None,
        on_open_tab: Callable[[str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.diff_item = diff_item
        self.on_open_tab = on_open_tab
        self.wrap_lines: bool = False
        self.render_markdown: bool = False
        self.classes("w-full flex-grow p-3 overflow-y-auto")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            if not self.diff_item:
                with ui.column().classes(
                    "w-full h-full items-center justify-center text-slate-400 gap-3 my-auto px-2"
                ):
                    ui.icon("difference", size="32px").classes("text-blue-400")
                    ui.label("Inspector Guide").classes(
                        "text-sm font-semibold text-white"
                    )
                    ui.label("No file selected or modified yet.").classes(
                        "text-xs font-mono text-slate-500"
                    )
                    guide_cards = (
                        (
                            "files",
                            "Workspace files",
                            "Browse and preview files",
                            "folder_open",
                            "Ctrl+P",
                        ),
                        (
                            "terminal",
                            "New terminal",
                            "Run commands in workspace",
                            "terminal",
                            "Ctrl+`",
                        ),
                        (
                            "jobs",
                            "Background jobs",
                            "Monitor and stop live jobs",
                            "work_outline",
                            "Jobs",
                        ),
                    )
                    with ui.column().classes("w-full gap-2 pt-2"):
                        for tab_id, title, subtitle, icon, badge in guide_cards:
                            with (
                                ui.card()
                                .classes(
                                    "w-full bg-[#11131a] hover:bg-[#1a1f2c] border border-[#232736] rounded-[20px] p-3 cursor-pointer transition-colors"
                                )
                                .on(
                                    "click",
                                    lambda _, t=tab_id: (
                                        self.on_open_tab(t)
                                        if self.on_open_tab
                                        else None
                                    ),
                                )
                            ):
                                with ui.row().classes(
                                    "w-full items-center justify-between"
                                ):
                                    with ui.row().classes("items-center gap-2.5"):
                                        ui.icon(icon, size="18px").classes(
                                            "text-blue-400"
                                        )
                                        with ui.column().classes("gap-0"):
                                            ui.label(title).classes(
                                                "text-xs font-semibold text-white"
                                            )
                                            ui.label(subtitle).classes(
                                                "text-[11px] text-slate-500"
                                            )
                                    ui.badge(badge, color="dark").classes(
                                        "font-mono text-[10px] text-slate-400"
                                    )
                return

            is_md = self.diff_item.file_path.lower().endswith(".md")

            # Header with path, line deltas, wrap toggle, markdown toggle, copy
            with ui.row().classes(
                "w-full items-center justify-between bg-[#161922] p-2 rounded-xl border border-[#232736] mb-3"
            ):
                with ui.row().classes("items-center gap-2 overflow-hidden flex-grow"):
                    ui.icon("description", size="16px").classes(
                        "text-blue-400 shrink-0"
                    )
                    ui.label(self.diff_item.file_path).classes(
                        "font-mono text-xs text-slate-200 truncate"
                    )

                with ui.row().classes("items-center gap-1 shrink-0"):
                    if self.diff_item.added_lines > 0:
                        ui.badge(
                            f"+{self.diff_item.added_lines}", color="emerald-9"
                        ).classes("font-mono text-[10px]")
                    if self.diff_item.removed_lines > 0:
                        ui.badge(
                            f"-{self.diff_item.removed_lines}", color="rose-9"
                        ).classes("font-mono text-[10px]")
                    if is_md:
                        ui.button(
                            "Preview" if not self.render_markdown else "Source",
                            on_click=self._toggle_markdown,
                        ).props("dense flat no-caps size=xs").classes(
                            "text-[11px] text-blue-400 hover:bg-[#1f2430] px-1.5 rounded"
                        )
                    ui.button(
                        icon="wrap_text",
                        on_click=self._toggle_wrap,
                    ).props("dense flat round size=xs").classes(
                        "text-blue-400"
                        if self.wrap_lines
                        else "text-slate-400 hover:text-white"
                    ).tooltip("Toggle line wrap")
                    ui.button(
                        icon="content_copy",
                        on_click=self._copy_diff,
                    ).props("dense flat round size=xs").classes(
                        "text-slate-400 hover:text-white"
                    ).tooltip("Copy content")

            if is_md and self.render_markdown:
                ui.markdown(
                    self.diff_item.new_content or self.diff_item.diff_text,
                    extras=["fenced-code-blocks", "tables"],
                ).classes(
                    "w-full text-sm text-slate-200 bg-[#0b0d13] p-3 rounded-xl border border-[#1e2230]"
                )
                return

            # Unified Diff / Source Lines Container with line numbers
            lines = self.diff_item.diff_text.splitlines()
            wrap_cls = (
                "whitespace-pre-wrap break-all" if self.wrap_lines else "whitespace-pre"
            )
            with ui.column().classes(
                "w-full font-mono text-xs bg-[#0b0d13] p-2 rounded-xl border border-[#1e2230] overflow-x-auto gap-0.5"
            ):
                for idx, line in enumerate(lines, start=1):
                    if line.startswith("+") and not line.startswith("+++"):
                        bg_cls = "bg-emerald-950/50 text-emerald-300"
                    elif line.startswith("-") and not line.startswith("---"):
                        bg_cls = "bg-rose-950/50 text-rose-300"
                    elif line.startswith("@@"):
                        bg_cls = "text-blue-400 font-semibold"
                    else:
                        bg_cls = "text-slate-300"
                    with ui.row().classes(
                        f"w-full items-start gap-2 px-1.5 py-0.5 {bg_cls} flex-nowrap"
                    ):
                        ui.label(str(idx)).classes(
                            "text-[10px] text-slate-600 select-none w-7 text-right shrink-0"
                        )
                        ui.label(line).classes(f"flex-grow {wrap_cls}")

    def _toggle_wrap(self) -> None:
        self.wrap_lines = not self.wrap_lines
        self._build_ui()

    def _toggle_markdown(self) -> None:
        self.render_markdown = not self.render_markdown
        self._build_ui()

    def _copy_diff(self) -> None:
        """Copy diff text to clipboard."""
        if self.diff_item and self.diff_item.diff_text:
            try:
                if getattr(core, "loop", None) is not None:
                    ui.run_javascript(
                        f"navigator.clipboard.writeText({repr(self.diff_item.diff_text)})"
                    )
                    ui.notify(
                        "Diff copied to clipboard",
                        type="positive",
                        position="top",
                        timeout=1200,
                    )
            except Exception:
                pass

    def update_diff(self, diff_item: MthDiffItem) -> None:
        """Update displayed diff item and refresh view."""
        self.diff_item = diff_item
        self.render_markdown = False
        self._build_ui()


class MthFileTree(ui.column):
    """Workspace filesystem explorer tree with search filter and dotfile toggle."""

    def __init__(
        self,
        workspace_root: str = ".",
        on_file_select: Callable[[str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.workspace_root = workspace_root
        self.on_file_select = on_file_select
        self.show_dotfiles: bool = False
        self.search_query: str = ""
        self.classes("w-full flex-grow p-3 overflow-y-auto")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            with ui.row().classes(
                "w-full items-center justify-between pb-2 mb-2 border-b border-[#232736]"
            ):
                with ui.row().classes("items-center gap-2 overflow-hidden"):
                    ui.icon("folder_open", size="16px").classes(
                        "text-amber-400 shrink-0"
                    )
                    ui.label(Path(self.workspace_root).resolve().name).classes(
                        "font-mono text-xs text-slate-300 font-semibold truncate"
                    )
                with ui.row().classes("items-center gap-0.5 shrink-0"):
                    ui.button(
                        icon="visibility" if self.show_dotfiles else "visibility_off",
                        on_click=self._toggle_dotfiles,
                    ).props("dense flat round size=xs").classes(
                        "text-blue-400" if self.show_dotfiles else "text-slate-400"
                    ).tooltip("Toggle dotfiles")
                    ui.button(icon="refresh", on_click=self._build_ui).props(
                        "dense flat round size=xs"
                    ).classes("text-slate-400").tooltip("Refresh files")

            # Search filter input
            with ui.row().classes(
                "w-full items-center gap-1.5 bg-[#11131a] border border-[#232736] rounded-lg px-2 py-0.5 mb-2"
            ):
                ui.icon("search", size="14px").classes("text-slate-500 shrink-0")
                self.search_input = (
                    ui.input(placeholder="Filter files...", value=self.search_query)
                    .props("dense borderless")
                    .classes("flex-grow text-xs font-mono text-slate-200")
                    .on("input", self._handle_search)
                )

            self.tree_container = ui.column().classes("w-full gap-0.5")
            self._render_tree()

    def _toggle_dotfiles(self) -> None:
        self.show_dotfiles = not self.show_dotfiles
        self._build_ui()

    def _handle_search(self, _e: Any) -> None:
        self.search_query = (self.search_input.value or "").strip().lower()
        self._render_tree()

    def _render_tree(self) -> None:
        self.tree_container.clear()
        with self.tree_container:
            root_path = Path(self.workspace_root)
            if not root_path.exists():
                ui.label(f"Path does not exist: {self.workspace_root}").classes(
                    "text-xs text-rose-400 font-mono"
                )
                return
            self._render_directory(root_path, depth=0)

    def _render_directory(self, dir_path: Path, depth: int) -> None:
        if depth > 4:
            return
        try:
            entries = sorted(
                dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())
            )
        except PermissionError:
            return

        for entry in entries:
            if entry.name in {
                "__pycache__",
                "node_modules",
                "dist",
                "build",
                ".venv",
                ".git",
            }:
                continue
            if not self.show_dotfiles and entry.name.startswith("."):
                continue

            indent = f"ml-{depth * 3}" if depth > 0 else ""
            if entry.is_dir():
                if self.search_query and self.search_query not in entry.name.lower():
                    # Still recurse to find matching children
                    self._render_directory(entry, depth + 1)
                    continue
                with ui.expansion(entry.name, icon="folder").classes(
                    f"w-full text-xs text-slate-300 {indent} py-0"
                ):
                    self._render_directory(entry, depth + 1)
            else:
                if self.search_query and self.search_query not in entry.name.lower():
                    continue
                with (
                    ui.row()
                    .classes(
                        f"w-full items-center gap-2 py-1 px-2 rounded-lg hover:bg-[#161922] cursor-pointer text-xs {indent}"
                    )
                    .on("click", lambda _, path=str(entry): self._handle_click(path))
                ):
                    ui.icon("description", size="14px").classes("text-slate-400")
                    ui.label(entry.name).classes(
                        "font-mono text-slate-300 truncate flex-grow"
                    )

    def _handle_click(self, file_path: str) -> None:
        if self.on_file_select:
            self.on_file_select(file_path)


class MthTerminalDock(ui.column):
    """Persistent Terminal panel displaying command history and live interactive output."""

    def __init__(self, on_run_command: Callable[[str], Any] | None = None) -> None:
        super().__init__()
        self.on_run_command = on_run_command
        self.history: list[tuple[str, str, int]] = []  # (cmd, output, exit_code)
        self.classes(
            "w-full flex-grow p-3 flex flex-col justify-between overflow-hidden bg-[#090a0f]"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            # Command log scroll area
            self.log_area = ui.scroll_area().classes(
                "w-full flex-grow font-mono text-xs gap-2 p-2 bg-[#0d0f15] rounded-xl border border-[#1e2230]"
            )
            with self.log_area:
                self.log_container = ui.column().classes("w-full gap-2")

            # Input dock
            with ui.row().classes(
                "w-full items-center gap-2 pt-2 border-t border-[#232736]"
            ):
                ui.label("$").classes("font-mono text-sm text-blue-400 font-bold")
                self.cmd_input = (
                    ui.input(placeholder="Run command...")
                    .props("dense borderless")
                    .classes("flex-grow font-mono text-xs text-slate-200")
                    .on("keydown.enter", self._handle_run)
                )
                ui.button(icon="send", on_click=self._handle_run).props(
                    "dense flat round size=sm"
                ).classes("text-blue-400").tooltip("Run command (Enter)")
                ui.button(icon="delete_sweep", on_click=self.clear_history).props(
                    "dense flat round size=sm"
                ).classes("text-slate-500 hover:text-rose-400").tooltip(
                    "Clear terminal"
                )

            self._refresh_history()

    def _refresh_history(self) -> None:
        self.log_container.clear()
        with self.log_container:
            for cmd, out, code in self.history:
                with ui.column().classes("w-full border-b border-[#1c202e] pb-1"):
                    with ui.row().classes("items-center justify-between w-full"):
                        ui.label(f"$ {cmd}").classes("text-blue-300 font-semibold")
                        badge_color = "emerald-9" if code == 0 else "rose-9"
                        ui.badge(f"exit {code}", color=badge_color).classes(
                            "text-[10px]"
                        )
                    if out:
                        ui.label(out).classes("text-slate-400 whitespace-pre-wrap pl-2")
        self.log_area.scroll_to(percent=1.0)

    def append_output(self, cmd: str, output: str, exit_code: int = 0) -> None:
        """Append executed command and its output to terminal history."""
        self.history.append((cmd, output, exit_code))
        self._refresh_history()

    def clear_history(self) -> None:
        """Clear all logged terminal commands and outputs."""
        self.history.clear()
        self._refresh_history()

    def _handle_run(self) -> None:
        cmd = (self.cmd_input.value or "").strip()
        if not cmd:
            return
        self.cmd_input.set_value("")
        if self.on_run_command:
            self.on_run_command(cmd)


class MthJobsPanel(ui.column):
    """Background jobs monitor with two-press Stop/Confirm stop and inline output."""

    def __init__(
        self,
        jobs: list[MthJobItem] | None = None,
        on_kill_job: Callable[[str], Any] | None = None,
        on_refresh: Callable[[], Any] | None = None,
    ) -> None:
        super().__init__()
        self.jobs: list[MthJobItem] = list(jobs or [])
        self.on_kill_job = on_kill_job
        self.on_refresh = on_refresh
        self._confirming_kill: set[str] = set()
        self.classes("w-full flex-grow p-3 overflow-y-auto gap-2")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            with ui.row().classes(
                "w-full items-center justify-between pb-2 border-b border-[#232736]"
            ):
                ui.label("Background Jobs").classes(
                    "font-mono text-xs font-semibold text-slate-300"
                )
                ui.button(icon="refresh", on_click=self._handle_refresh).props(
                    "dense flat round size=xs"
                ).classes("text-slate-400 hover:text-white").tooltip("Refresh jobs")

            if not self.jobs:
                with ui.column().classes(
                    "w-full items-center justify-center py-8 text-slate-500 gap-1"
                ):
                    ui.icon("work_outline", size="28px").classes("text-slate-600")
                    ui.label("No background jobs").classes("text-xs font-mono")
                return

            for job in self.jobs:
                is_running = job.status == "running"
                dot_cls = (
                    "bg-blue-400 animate-pulse"
                    if is_running
                    else (
                        "bg-emerald-400" if job.status == "completed" else "bg-rose-400"
                    )
                )
                with ui.card().classes(
                    "w-full bg-[#11131a] border border-[#232736] rounded-xl p-2.5 gap-1.5"
                ):
                    with ui.row().classes("w-full items-center justify-between"):
                        with ui.row().classes(
                            "items-center gap-2 overflow-hidden flex-grow"
                        ):
                            ui.element("div").classes(
                                f"w-2 h-2 rounded-full {dot_cls} shrink-0"
                            )
                            ui.label(job.command or job.job_id).classes(
                                "font-mono text-xs text-slate-200 truncate"
                            )
                        with ui.row().classes("items-center gap-1.5 shrink-0"):
                            ui.label(f"{job.elapsed_s:.1f}s").classes(
                                "font-mono text-[10px] text-slate-500"
                            )
                            if is_running:
                                confirming = job.job_id in self._confirming_kill
                                ui.button(
                                    "Confirm stop" if confirming else "Stop",
                                    on_click=lambda _, jid=job.job_id: (
                                        self._handle_stop_click(jid)
                                    ),
                                    color="negative" if confirming else "warning",
                                ).props("dense flat no-caps size=xs").classes(
                                    "text-[10px] font-mono px-1.5 rounded"
                                )
                    if job.output:
                        with ui.expansion("Output", icon="terminal").classes(
                            "w-full text-[11px] text-slate-400"
                        ):
                            ui.code(job.output).classes(
                                "w-full bg-[#090a0f] text-[11px] font-mono rounded"
                            )

    def _handle_stop_click(self, job_id: str) -> None:
        if job_id not in self._confirming_kill:
            self._confirming_kill.add(job_id)
            self._build_ui()
            return
        self._confirming_kill.discard(job_id)
        if self.on_kill_job:
            self.on_kill_job(job_id)

    def _handle_refresh(self) -> None:
        if self.on_refresh:
            self.on_refresh()

    def set_jobs(self, jobs: list[MthJobItem]) -> None:
        """Replace displayed jobs and refresh UI."""
        self.jobs = list(jobs)
        self._build_ui()


class MthInspectorDrawer(ui.element):
    """The 4-tab Right Inspector Track (Diff / File Explorer / Terminal / Jobs)."""

    def __init__(
        self,
        workspace_root: str = ".",
        active_diff: MthDiffItem | None = None,
        on_close: Callable[[], Any] | None = None,
        on_file_select: Callable[[str], Any] | None = None,
        on_run_command: Callable[[str], Any] | None = None,
        on_kill_job: Callable[[str], Any] | None = None,
        on_refresh_jobs: Callable[[], Any] | None = None,
    ) -> None:
        super().__init__("aside")
        self.workspace_root = workspace_root
        self.active_diff = active_diff
        self.on_close = on_close
        self.on_file_select = on_file_select
        self.on_run_command = on_run_command
        self.on_kill_job = on_kill_job
        self.on_refresh_jobs = on_refresh_jobs
        self.active_tab = "diff"
        self.is_fullscreen = False

        self.classes(
            "w-96 h-full bg-[#0d0f15] border-l border-[#232736] flex flex-col justify-between shrink-0 overflow-hidden"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            # 1. Header with Tab Strip & Close Button
            with ui.row().classes(
                "w-full h-11 items-center justify-between px-3 bg-[#11131a] border-b border-[#232736] shrink-0"
            ):
                with ui.row().classes("items-center gap-1"):
                    self.diff_btn = (
                        ui.button(
                            "Diff",
                            icon="difference",
                            on_click=lambda: self.set_tab("diff"),
                        )
                        .props("dense flat no-caps size=sm")
                        .classes(
                            "font-mono text-xs text-blue-400 bg-[#1c202e] rounded-lg px-2"
                        )
                    )
                    self.files_btn = (
                        ui.button(
                            "Files",
                            icon="folder",
                            on_click=lambda: self.set_tab("files"),
                        )
                        .props("dense flat no-caps size=sm")
                        .classes(
                            "font-mono text-xs text-slate-400 rounded-lg px-2 hover:bg-[#161922]"
                        )
                    )
                    self.term_btn = (
                        ui.button(
                            "Terminal",
                            icon="terminal",
                            on_click=lambda: self.set_tab("terminal"),
                        )
                        .props("dense flat no-caps size=sm")
                        .classes(
                            "font-mono text-xs text-slate-400 rounded-lg px-2 hover:bg-[#161922]"
                        )
                    )
                    self.jobs_btn = (
                        ui.button(
                            "Jobs",
                            icon="work_outline",
                            on_click=lambda: self.set_tab("jobs"),
                        )
                        .props("dense flat no-caps size=sm")
                        .classes(
                            "font-mono text-xs text-slate-400 rounded-lg px-2 hover:bg-[#161922]"
                        )
                    )

                with ui.row().classes("items-center gap-1"):
                    self.expand_btn = (
                        ui.button(icon="fullscreen", on_click=self.toggle_fullscreen)
                        .props("dense flat round size=sm")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with self.expand_btn:
                        ui.tooltip("Toggle fullscreen inspector").classes("text-xs")

                    ui.button(icon="close", on_click=self._handle_close).props(
                        "dense flat round size=sm"
                    ).classes("text-slate-400 hover:text-white")

            # 2. Body Container for Tabs
            self.body_container = ui.column().classes(
                "w-full flex-grow overflow-hidden"
            )
            with self.body_container:
                self.diff_view = MthDiffPreview(
                    diff_item=self.active_diff,
                    on_open_tab=self.set_tab,
                )
                self.file_tree = MthFileTree(
                    workspace_root=self.workspace_root,
                    on_file_select=self._handle_file_select,
                )
                self.terminal = MthTerminalDock(on_run_command=self.on_run_command)
                self.jobs_panel = MthJobsPanel(
                    on_kill_job=self.on_kill_job,
                    on_refresh=self.on_refresh_jobs,
                )

            self._update_tab_visibility()

    def set_tab(self, tab: str) -> None:
        """Switch active inspector tab ('diff', 'files', 'terminal', 'jobs')."""
        self.active_tab = tab
        self._update_tab_visibility()

    def toggle_fullscreen(self) -> bool:
        """Toggle inspector between standard docked width and fullscreen overlay."""
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            self.classes(remove="w-96", add="w-full absolute inset-0 z-30")
            self.expand_btn.props("icon=fullscreen_exit")
        else:
            self.classes(remove="w-full absolute inset-0 z-30", add="w-96")
            self.expand_btn.props("icon=fullscreen")
        return self.is_fullscreen

    def _update_tab_visibility(self) -> None:
        self.diff_view.set_visibility(self.active_tab == "diff")
        self.file_tree.set_visibility(self.active_tab == "files")
        self.terminal.set_visibility(self.active_tab == "terminal")
        self.jobs_panel.set_visibility(self.active_tab == "jobs")

        # Update tab button styles
        active_cls = "text-blue-400 bg-[#1c202e]"
        inactive_cls = "text-slate-400 bg-transparent"

        self.diff_btn.classes(
            replace=active_cls if self.active_tab == "diff" else inactive_cls
        )
        self.files_btn.classes(
            replace=active_cls if self.active_tab == "files" else inactive_cls
        )
        self.term_btn.classes(
            replace=active_cls if self.active_tab == "terminal" else inactive_cls
        )
        self.jobs_btn.classes(
            replace=active_cls if self.active_tab == "jobs" else inactive_cls
        )

    def show_diff(self, diff_item: MthDiffItem) -> None:
        """Display diff and switch to diff tab."""
        self.active_diff = diff_item
        self.diff_view.update_diff(diff_item)
        self.set_tab("diff")

    def show_file(self, file_path: str) -> None:
        """Read a file and show it in the diff preview."""
        p = Path(file_path)
        if p.exists() and p.is_file():
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                diff = MthDiffItem(
                    file_path=file_path,
                    new_content=content,
                    diff_text=content,
                )
                self.show_diff(diff)
            except Exception as e:
                diff = MthDiffItem(
                    file_path=file_path, diff_text=f"Error reading file: {e}"
                )
                self.show_diff(diff)

    def update_jobs(self, jobs: list[MthJobItem]) -> None:
        """Update the Jobs tab with current background jobs."""
        self.jobs_panel.set_jobs(jobs)

    def _handle_file_select(self, file_path: str) -> None:
        self.show_file(file_path)
        if self.on_file_select:
            self.on_file_select(file_path)

    def _handle_close(self) -> None:
        if self.on_close:
            self.on_close()


def generate_unified_diff(file_path: str, old_text: str, new_text: str) -> MthDiffItem:
    """Helper to generate a unified diff and MthDiffItem from two text states."""
    old_lines = old_text.splitlines(keepends=True)
    new_lines = new_text.splitlines(keepends=True)
    diff_lines = list(
        difflib.unified_diff(old_lines, new_lines, fromfile=file_path, tofile=file_path)
    )

    added = sum(
        1 for line in diff_lines if line.startswith("+") and not line.startswith("+++")
    )
    removed = sum(
        1 for line in diff_lines if line.startswith("-") and not line.startswith("---")
    )
    diff_text = "".join(diff_lines)

    return MthDiffItem(
        file_path=file_path,
        old_content=old_text,
        new_content=new_text,
        diff_text=diff_text,
        added_lines=added,
        removed_lines=removed,
    )
