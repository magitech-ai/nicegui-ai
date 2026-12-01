"""Central conversation timeline, deliberation disclosure, trajectory view, and message chrome for Magitech Harness."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import Any

from nicegui import core, ui

from .state import (
    MthDeliverableItem,
    MthSession,
    MthToolCallItem,
    MthTrajectoryEntry,
    MthTurnItem,
    ToolExecutionStatus,
    format_clock_time,
)
from .tool_card import MthToolCard, create_tool_card


def clean_first_line(text: str) -> str:
    """Extract and sanitize first line of reasoning for collapsed summary preview."""
    if not text:
        return ""
    line = text.splitlines()[0] if text.splitlines() else ""
    return line.replace("**", "").strip()


class MthTurnUsageDialog:
    """Dialog displaying granular per-turn token accounting."""

    @staticmethod
    def show(turn: MthTurnItem) -> None:
        with (
            ui.dialog() as dialog,
            ui.card().classes(
                "bg-[#11131a] border border-[#232736] text-slate-200 p-4 min-w-[320px] rounded-xl"
            ),
        ):
            with ui.row().classes(
                "w-full items-center justify-between border-b border-[#232736] pb-2 mb-3"
            ):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("storage", size="16px").classes("text-emerald-400")
                    ui.label("Turn Token Accounting").classes(
                        "font-semibold text-sm text-white"
                    )
                ui.button(icon="close", on_click=dialog.close).props(
                    "dense flat round size=sm"
                )

            total_prompt = (
                turn.uncached_input_tokens
                + turn.cache_read_tokens
                + turn.cache_write_tokens
            )
            cache_hit = (
                round((turn.cache_read_tokens / total_prompt) * 100.0, 1)
                if total_prompt > 0
                else None
            )
            cache_hit_str = f"{cache_hit}%" if cache_hit is not None else "N/A"

            with ui.column().classes("w-full gap-2 text-xs font-mono"):
                if turn.model_name:
                    MthTurnUsageDialog._render_row(
                        "Model", turn.model_name, "text-blue-400"
                    )
                MthTurnUsageDialog._render_row(
                    "Total Tokens", f"{turn.tokens_used:,}", "text-emerald-400"
                )
                MthTurnUsageDialog._render_row(
                    "Cache Hit Ratio", cache_hit_str, "text-emerald-300"
                )
                MthTurnUsageDialog._render_row(
                    "Uncached Input", f"{turn.uncached_input_tokens:,}"
                )
                MthTurnUsageDialog._render_row(
                    "Cache Read", f"{turn.cache_read_tokens:,}"
                )
                MthTurnUsageDialog._render_row(
                    "Cache Write", f"{turn.cache_write_tokens:,}"
                )
                MthTurnUsageDialog._render_row(
                    "Output Tokens", f"{turn.output_tokens:,}"
                )
        dialog.open()

    @staticmethod
    def _render_row(label: str, value: str, value_cls: str = "text-slate-200") -> None:
        with ui.row().classes(
            "w-full justify-between items-center py-1 border-b border-[#1c202e]"
        ):
            ui.label(label).classes("text-slate-400")
            ui.label(value).classes(f"font-semibold {value_cls}")


class MthUserBubble(ui.column):
    """Right-aligned user prompt directive with clock and action toolbar."""

    def __init__(
        self,
        turn: MthTurnItem,
        on_copy: Callable[[str], Any] | None = None,
        on_fork: Callable[[str], Any] | None = None,
        on_edit: Callable[[str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.turn = turn
        self.on_copy = on_copy
        self.on_fork = on_fork
        self.on_edit = on_edit
        self.classes("w-full items-end gap-1.5 group")
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            # Main prompt card
            with ui.card().classes(
                "bg-[#1c202e] border border-[#2c3345] text-slate-100 px-4 py-2.5 rounded-2xl rounded-tr-sm max-w-[85%] text-sm shadow-md"
            ):
                ui.label(self.turn.user_text).classes(
                    "leading-relaxed whitespace-pre-wrap"
                )

            # Action Toolbar below bubble (Timestamp, Copy, Fork, Edit)
            with ui.row().classes(
                "items-center gap-1 text-[11px] font-mono text-slate-500 opacity-60 group-hover:opacity-100 transition-opacity pr-1"
            ):
                clock_text = format_clock_time(self.turn.created_at)
                if clock_text:
                    ui.label(clock_text).classes("mr-1 text-[10px]")

                btn_copy = (
                    ui.button(icon="content_copy", on_click=self._handle_copy)
                    .props("dense flat round size=xs")
                    .classes("text-slate-400 hover:text-white")
                )
                with btn_copy:
                    ui.tooltip("Copy prompt").classes("text-xs")

                if self.on_fork:
                    btn_fork = (
                        ui.button(
                            icon="fork_right",
                            on_click=self._handle_fork,
                        )
                        .props("dense flat round size=xs")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with btn_fork:
                        ui.tooltip("Fork session at this turn").classes("text-xs")

                if self.on_edit:
                    btn_edit = (
                        ui.button(
                            icon="edit",
                            on_click=self._handle_edit,
                        )
                        .props("dense flat round size=xs")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with btn_edit:
                        ui.tooltip("Edit prompt in composer").classes("text-xs")

    def _handle_copy(self) -> None:
        try:
            if getattr(core, "loop", None) is not None:
                ui.run_javascript(
                    f"navigator.clipboard.writeText({repr(self.turn.user_text)})"
                )
                ui.notify(
                    "Prompt copied to clipboard",
                    type="positive",
                    position="top",
                    timeout=1200,
                )
        except Exception:
            pass
        if self.on_copy:
            self.on_copy(self.turn.user_text)

    def _handle_fork(self) -> None:
        if self.on_fork:
            self.on_fork(self.turn.turn_id)

    def _handle_edit(self) -> None:
        if self.on_edit:
            self.on_edit(self.turn.user_text)


class MthReasoningRow(ui.expansion):
    """Assistant deliberation fold with live preview and duration tracking."""

    def __init__(self, initial_thought: str = "", is_running: bool = False) -> None:
        super().__init__("Thinking", icon="psychology")
        self.start_time = time.time() if is_running else None
        self.is_running = is_running
        self.thoughts: list[str] = [initial_thought] if initial_thought else []

        self.classes(
            "w-full text-xs text-amber-400 bg-[#11131a] border border-[#232736] rounded-xl transition-all"
        )
        self._build_header_and_body()

    def _build_header_and_body(self) -> None:
        with self:
            with ui.row().classes(
                "w-full items-center justify-between pb-1 text-slate-400"
            ):
                with ui.row().classes("items-center gap-1.5 overflow-hidden flex-grow"):
                    self.status_dot = ui.element("div").classes(
                        f"w-2 h-2 rounded-full {'bg-amber-400 animate-pulse' if self.is_running else 'bg-amber-600'} shrink-0"
                    )
                    self.preview_label = ui.label("").classes(
                        "text-[11px] text-slate-400 italic truncate max-w-[70%]"
                    )
                with ui.row().classes("items-center gap-1 shrink-0"):
                    self.duration_badge = ui.badge("0.0s", color="amber-9").classes(
                        "font-mono text-[10px]"
                    )
                    btn_copy = (
                        ui.button(icon="content_copy", on_click=self._handle_copy)
                        .props("dense flat round size=xs")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with btn_copy:
                        ui.tooltip("Copy deliberation").classes("text-xs")

            self.body_label = ui.label("").classes(
                "font-mono text-xs text-slate-300 p-2 whitespace-pre-wrap leading-relaxed bg-[#0c0d12] rounded border border-[#1e2230]"
            )
        self._refresh()

    def append_thought(self, text: str) -> None:
        """Append thought delta to deliberation."""
        self.thoughts.append(text)
        self._refresh()

    def set_running(self, running: bool) -> None:
        """Update active thinking state and finalize duration."""
        self.is_running = running
        if not running and self.start_time is not None:
            elapsed = time.time() - self.start_time
            self.duration_badge.set_text(f"{elapsed:.1f}s")
            self.status_dot.classes(
                replace="w-2 h-2 rounded-full bg-amber-600 shrink-0"
            )
        elif running:
            self.start_time = time.time()
            self.status_dot.classes(
                replace="w-2 h-2 rounded-full bg-amber-400 animate-pulse shrink-0"
            )
        self._refresh()

    def _refresh(self) -> None:
        full_text = "\n".join(self.thoughts)
        self.body_label.set_text(full_text)
        first_line = clean_first_line(full_text)
        self.preview_label.set_text(first_line)
        if self.is_running and self.start_time is not None:
            elapsed = time.time() - self.start_time
            self.duration_badge.set_text(f"{elapsed:.1f}s")

    def _handle_copy(self) -> None:
        full_text = "\n".join(self.thoughts)
        try:
            if getattr(core, "loop", None) is not None:
                ui.run_javascript(f"navigator.clipboard.writeText({repr(full_text)})")
                ui.notify(
                    "Reasoning copied to clipboard",
                    type="positive",
                    position="top",
                    timeout=1200,
                )
        except Exception:
            pass


class MthDeliverablesCard(ui.card):
    """Changed-files / deliverables summary card matching DSH ui-deliverables."""

    def __init__(
        self,
        deliverables: list[MthDeliverableItem],
        on_open_deliverable: Callable[[MthDeliverableItem], Any] | None = None,
    ) -> None:
        super().__init__()
        self.deliverables = deliverables
        self.on_open_deliverable = on_open_deliverable
        self.classes(
            "w-full bg-[#11131a] border border-[#232736] rounded-2xl p-3 gap-1.5 my-1"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("w-full items-center justify-between pb-1"):
                with ui.row().classes("items-center gap-1.5"):
                    ui.icon("difference", size="14px").classes("text-blue-400")
                    ui.label(f"Changed files ({len(self.deliverables)})").classes(
                        "text-xs font-semibold text-slate-200"
                    )
            for item in self.deliverables:
                with (
                    ui.row()
                    .classes(
                        "w-full items-center justify-between px-2 py-1.5 rounded-lg hover:bg-[#1a1f2c] cursor-pointer transition-colors"
                    )
                    .on("click", lambda _, d=item: self._open(d))
                ):
                    with ui.row().classes("items-center gap-2 overflow-hidden"):
                        ui.icon("description", size="14px").classes(
                            "text-slate-400 shrink-0"
                        )
                        ui.label(item.file_path).classes(
                            "font-mono text-xs text-slate-200 truncate"
                        )
                    with ui.row().classes(
                        "items-center gap-1 shrink-0 font-mono text-[10px]"
                    ):
                        if item.added_lines > 0:
                            ui.label(f"+{item.added_lines}").classes("text-emerald-400")
                        if item.removed_lines > 0:
                            ui.label(f"-{item.removed_lines}").classes("text-rose-400")

    def _open(self, item: MthDeliverableItem) -> None:
        if self.on_open_deliverable:
            self.on_open_deliverable(item)


class MthAssistantBubble(ui.column):
    """Assistant output prose container with code highlighting and actions toolbar."""

    def __init__(
        self,
        turn: MthTurnItem,
        on_copy: Callable[[str], Any] | None = None,
        on_fork: Callable[[str], Any] | None = None,
        on_feedback: Callable[[str, str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.turn = turn
        self.on_copy = on_copy
        self.on_fork = on_fork
        self.on_feedback = on_feedback
        self.classes("w-full gap-1 group")
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            self.markdown = ui.markdown(
                self.turn.assistant_text,
                extras=["fenced-code-blocks", "tables"],
            ).classes("w-full text-sm leading-relaxed text-slate-200")

            # Assistant Action Toolbar (Timestamp, Copy, Fork, Feedback, Usage)
            with ui.row().classes(
                "items-center gap-2 text-[11px] font-mono text-slate-500 opacity-60 group-hover:opacity-100 transition-opacity pt-1 pl-1"
            ):
                clock_text = format_clock_time(self.turn.created_at)
                if clock_text:
                    ui.label(clock_text).classes("text-[10px]")

                btn_copy = (
                    ui.button(icon="content_copy", on_click=self._handle_copy)
                    .props("dense flat round size=xs")
                    .classes("text-slate-400 hover:text-white")
                )
                with btn_copy:
                    ui.tooltip("Copy response").classes("text-xs")

                if self.on_fork:
                    btn_fork = (
                        ui.button(
                            icon="fork_right",
                            on_click=self._handle_fork,
                        )
                        .props("dense flat round size=xs")
                        .classes("text-slate-400 hover:text-white")
                    )
                    with btn_fork:
                        ui.tooltip("Fork session at this turn").classes("text-xs")

                # Feedback buttons (Like / Dislike)
                self.like_btn = (
                    ui.button(
                        icon="thumb_up",
                        on_click=lambda: self._handle_feedback("like"),
                    )
                    .props("dense flat round size=xs")
                    .classes(
                        "text-emerald-400"
                        if self.turn.feedback == "like"
                        else "text-slate-400 hover:text-emerald-400"
                    )
                )
                with self.like_btn:
                    ui.tooltip("Good response").classes("text-xs")

                self.dislike_btn = (
                    ui.button(
                        icon="thumb_down",
                        on_click=lambda: self._handle_feedback("dislike"),
                    )
                    .props("dense flat round size=xs")
                    .classes(
                        "text-rose-400"
                        if self.turn.feedback == "dislike"
                        else "text-slate-400 hover:text-rose-400"
                    )
                )
                with self.dislike_btn:
                    ui.tooltip("Needs improvement").classes("text-xs")

                if self.turn.tokens_used > 0:
                    with (
                        ui.button(on_click=lambda: MthTurnUsageDialog.show(self.turn))
                        .props("dense flat no-caps size=xs")
                        .classes(
                            "text-[10px] font-mono text-emerald-400 hover:text-emerald-300 bg-[#161922] px-2 py-0.5 rounded border border-[#232736]"
                        )
                    ):
                        ui.icon("storage", size="12px").classes("mr-1")
                        ui.label(f"{self.turn.tokens_used:,} tok")

    def set_content(self, text: str) -> None:
        """Update markdown content."""
        self.turn.assistant_text = text
        self.markdown.set_content(text)

    def _handle_fork(self) -> None:
        if self.on_fork:
            self.on_fork(self.turn.turn_id)

    def _handle_feedback(self, rating: str) -> None:
        self.turn.feedback = None if self.turn.feedback == rating else rating
        self.like_btn.classes(
            replace="text-emerald-400"
            if self.turn.feedback == "like"
            else "text-slate-400 hover:text-emerald-400"
        )
        self.dislike_btn.classes(
            replace="text-rose-400"
            if self.turn.feedback == "dislike"
            else "text-slate-400 hover:text-rose-400"
        )
        if self.on_feedback and self.turn.feedback is not None:
            self.on_feedback(self.turn.turn_id, self.turn.feedback)

    def _handle_copy(self) -> None:
        try:
            if getattr(core, "loop", None) is not None:
                ui.run_javascript(
                    f"navigator.clipboard.writeText({repr(self.turn.assistant_text)})"
                )
                ui.notify(
                    "Response copied to clipboard",
                    type="positive",
                    position="top",
                    timeout=1200,
                )
        except Exception:
            pass
        if self.on_copy:
            self.on_copy(self.turn.assistant_text)


class MthCompactionItem(ui.row):
    """Expandable fold marking historical turns folded into a summary checkpoint."""

    def __init__(
        self, summary: str, folded_count: int = 0, tokens_saved: int = 0
    ) -> None:
        super().__init__()
        self.summary = summary
        self.folded_count = folded_count
        self.tokens_saved = tokens_saved
        self.classes("w-full items-center justify-center my-3")
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            with ui.expansion("Context Compaction", icon="compress").classes(
                "w-full max-w-2xl text-xs text-blue-400 bg-[#11131a] border border-[#232736] rounded-xl shadow-sm"
            ):
                with ui.row().classes(
                    "w-full items-center justify-between pb-1 text-slate-400 text-[11px] font-mono"
                ):
                    if self.folded_count > 0:
                        ui.label(
                            f"Folded {self.folded_count} turns into durable checkpoint"
                        )
                    if self.tokens_saved > 0:
                        ui.badge(
                            f"Saved {self.tokens_saved:,} tokens", color="blue-9"
                        ).classes("text-[10px]")

                ui.markdown(self.summary).classes(
                    "font-mono text-xs text-slate-300 p-2 whitespace-pre-wrap"
                )


class MthRunningTail(ui.row):
    """Live streaming status tail with elapsed stopwatch timer."""

    def __init__(self, status_label: str = "Thinking...") -> None:
        super().__init__()
        self.status_label = status_label
        self.start_time = time.time()
        self.classes("w-full items-center gap-2 py-3 select-none")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            ui.element("div").classes("flex-grow border-b border-[#232736]/60")
            with ui.row().classes(
                "items-center gap-2 bg-[#161922] border border-[#262b3a] rounded-full px-3 py-1 shadow-md"
            ):
                ui.element("div").classes(
                    "w-2 h-2 rounded-full bg-blue-500 animate-pulse"
                )
                self.label = ui.label(self.status_label).classes(
                    "font-mono text-xs text-blue-300 font-medium"
                )
                self.timer_label = ui.label("0.0s").classes(
                    "font-mono text-[10px] text-slate-400"
                )
            ui.element("div").classes("flex-grow border-b border-[#232736]/60")

    def update_label(self, label: str) -> None:
        """Update current status text."""
        self.status_label = label
        self.label.set_text(label)

    def tick(self) -> None:
        """Update elapsed timer reading."""
        elapsed = time.time() - self.start_time
        self.timer_label.set_text(f"{elapsed:.1f}s")


class MthTurnNavigator(ui.column):
    """Vertical mini-rail allowing direct jumping to discrete conversation turns."""

    def __init__(self, on_jump_to_turn: Callable[[str], Any] | None = None) -> None:
        super().__init__()
        self.on_jump_to_turn = on_jump_to_turn
        self.classes(
            "absolute left-2 top-8 z-20 flex flex-col gap-1.5 p-1 bg-[#11131a]/80 backdrop-blur-md border border-[#232736]/60 rounded-full"
        )
        self.turn_marks: list[tuple[str, str]] = []

    def reset(self) -> None:
        """Clear all turn marks."""
        self.turn_marks.clear()
        self.clear()

    def add_turn_mark(self, turn_id: str, summary: str, on_click_callback: Any) -> None:
        """Add a clickable turn mark pill into the rail."""
        self.turn_marks.append((turn_id, summary))
        with self:
            btn = (
                ui.button(on_click=on_click_callback)
                .props("dense round flat size=xs")
                .classes(
                    "w-6 h-6 text-[10px] font-mono text-slate-400 hover:text-white hover:bg-[#232736] rounded-full"
                )
            )
            with btn:
                ui.label(str(len(self.turn_marks)))
                ui.tooltip(f"Turn {len(self.turn_marks)}: {summary[:40]}...").classes(
                    "text-xs"
                )


class MthTrajectoryView(ui.column):
    """Turn-aware Trajectory event ledger matching DSH ui-trajectory."""

    def __init__(self, entries: list[MthTrajectoryEntry] | None = None) -> None:
        super().__init__()
        self.entries: list[MthTrajectoryEntry] = list(entries or [])
        self.search_query: str = ""
        self.classes("w-full flex-grow overflow-hidden flex flex-col px-6 py-4 gap-3")
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            # Toolbar
            with ui.row().classes(
                "w-full max-w-4xl mx-auto items-center justify-between gap-2 pb-2 border-b border-[#232736]"
            ):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("timeline", size="18px").classes("text-blue-400")
                    ui.label("Session Trajectory").classes(
                        "text-sm font-semibold text-white"
                    )
                    self.count_badge = ui.badge(
                        str(len(self.entries)), color="blue-9"
                    ).classes("font-mono text-[10px]")
                with ui.row().classes(
                    "items-center gap-1.5 bg-[#11131a] border border-[#232736] rounded-lg px-2 py-0.5 w-64"
                ):
                    ui.icon("search", size="14px").classes("text-slate-500")
                    self.search_input = (
                        ui.input(placeholder="Filter events...")
                        .props("dense borderless")
                        .classes("flex-grow text-xs font-mono text-slate-200")
                        .on("input", self._on_search)
                    )

            self.scroll_area = ui.scroll_area().classes("w-full flex-grow")
            with self.scroll_area:
                self.list_container = ui.column().classes(
                    "w-full max-w-4xl mx-auto gap-1.5 pb-12"
                )
            self._render_entries()

    def _on_search(self, _e: Any) -> None:
        self.search_query = (self.search_input.value or "").strip().lower()
        self._render_entries()

    def add_entry(self, entry: MthTrajectoryEntry) -> None:
        """Append one trajectory event and re-render."""
        self.entries.append(entry)
        self.count_badge.set_text(str(len(self.entries)))
        self._render_entries()

    def set_entries(self, entries: list[MthTrajectoryEntry]) -> None:
        """Replace all trajectory entries and re-render."""
        self.entries = list(entries)
        self.count_badge.set_text(str(len(self.entries)))
        self._render_entries()

    def _render_entries(self) -> None:
        self.list_container.clear()
        q = self.search_query
        filtered = [
            e
            for e in self.entries
            if not q
            or q in e.kind.lower()
            or q in e.title.lower()
            or q in json.dumps(e.payload, default=str).lower()
        ]
        with self.list_container:
            if not filtered:
                with ui.column().classes(
                    "w-full items-center justify-center py-12 text-slate-500 gap-1"
                ):
                    ui.icon("timeline", size="32px").classes("text-slate-600")
                    ui.label("No trajectory events recorded yet.").classes(
                        "text-xs font-mono"
                    )
                return
            for entry in filtered:
                badge_color = (
                    "blue-9"
                    if "tool" in entry.kind
                    else ("emerald-9" if "text" in entry.kind else "grey-8")
                )
                with ui.expansion(
                    f"#{entry.seq}  {entry.kind}  —  {entry.title}",
                    icon="data_object",
                ).classes(
                    "w-full bg-[#11131a] border border-[#232736] rounded-xl text-xs font-mono text-slate-200"
                ):
                    with ui.row().classes("items-center gap-2 pb-1"):
                        ui.badge(entry.kind, color=badge_color).classes("text-[10px]")
                        ui.label(format_clock_time(entry.timestamp)).classes(
                            "text-[10px] text-slate-500"
                        )
                    ui.label(
                        json.dumps(entry.payload, indent=2, sort_keys=True, default=str)
                    ).classes(
                        "w-full bg-[#090a0f] text-xs font-mono text-slate-300 p-2 rounded whitespace-pre-wrap overflow-x-auto"
                    )


class MthTimeline(ui.element):
    """The chronological stream of conversation turns displaying directives, deliberation, and tools."""

    def __init__(
        self,
        on_fork_turn: Callable[[str], Any] | None = None,
        on_edit_prompt: Callable[[str], Any] | None = None,
        on_feedback: Callable[[str, str], Any] | None = None,
        on_open_deliverable: Callable[[MthDeliverableItem], Any] | None = None,
        on_starter_prompt: Callable[[str], Any] | None = None,
        workspace_name: str = "default",
    ) -> None:
        super().__init__("div")
        self.on_fork_turn = on_fork_turn
        self.on_edit_prompt = on_edit_prompt
        self.on_feedback = on_feedback
        self.on_open_deliverable = on_open_deliverable
        self.on_starter_prompt = on_starter_prompt
        self.workspace_name = workspace_name
        self.classes("w-full flex-grow relative overflow-hidden flex flex-col")

        self.rendered_turns: dict[str, MthTurnItem] = {}
        self._turn_containers: dict[str, ui.column] = {}
        self._tool_containers: dict[str, ui.column] = {}
        self._tool_cards: dict[str, MthToolCard] = {}
        self._reasoning_rows: dict[str, MthReasoningRow] = {}
        self._assistant_bubbles: dict[str, MthAssistantBubble] = {}
        self.running_tail: MthRunningTail | None = None
        self._hero_container: ui.column | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            # 1. Turn Navigator Rail (hidden until turns exist)
            self.navigator = MthTurnNavigator()
            self.navigator.set_visibility(False)

            # 2. Main Scroll Area
            self.scroll_area = ui.scroll_area().classes("w-full h-full px-8 py-6")
            with self.scroll_area:
                self.content_column = ui.column().classes(
                    "w-full max-w-3xl mx-auto gap-6 pb-20"
                )
                self._render_empty_hero()

            # 3. Floating "Scroll to Bottom" Button (hidden until turns exist)
            self.to_bottom_btn = (
                ui.button(icon="keyboard_arrow_down", on_click=self.scroll_to_bottom)
                .props("dense round unelevated color=primary")
                .classes(
                    "absolute right-6 bottom-4 z-20 shadow-lg text-white hover:scale-105 transition-transform"
                )
            )
            self.to_bottom_btn.set_visibility(False)

    def _render_empty_hero(self) -> None:
        """Render centered DSH-parity empty hero state when a session has no turns."""
        with self.content_column:
            self._hero_container = ui.column().classes(
                "w-full items-center justify-center py-16 gap-4 text-center"
            )
            with self._hero_container:
                ui.icon("terminal", size="40px").classes("text-blue-400")
                ui.label("What can I help you build?").classes(
                    "text-xl font-semibold text-slate-100 tracking-tight"
                )
                with ui.row().classes(
                    "items-center gap-1.5 px-3 py-1 rounded-full bg-[#161922] border border-[#232736] text-xs font-mono text-slate-400"
                ):
                    ui.icon("folder_open", size="14px").classes("text-amber-400")
                    ui.label(self.workspace_name)

                starters = [
                    "Summarize this repository's architecture",
                    "Run the test suite and inspect any failures",
                    "Plan a refactor for the active module",
                ]
                with ui.row().classes("flex-wrap justify-center gap-2 pt-2"):
                    for prompt in starters:
                        ui.button(
                            prompt,
                            on_click=lambda _, p=prompt: self._handle_starter(p),
                        ).props("dense flat no-caps size=sm").classes(
                            "text-xs text-slate-300 bg-[#141722] hover:bg-[#1f2535] border border-[#262c3d] rounded-xl px-3 py-1.5"
                        )

    def _handle_starter(self, prompt: str) -> None:
        if self.on_starter_prompt:
            self.on_starter_prompt(prompt)

    def _hide_hero(self) -> None:
        if self._hero_container is not None:
            self._hero_container.set_visibility(False)

    def scroll_to_bottom(self) -> None:
        """Smoothly scroll to the bottom of the timeline."""
        self.scroll_area.scroll_to(percent=1.0)

    def scroll_to_turn(self, turn_id: str) -> None:
        """Scroll to a specific turn container."""
        if turn_id in self._turn_containers:
            container = self._turn_containers[turn_id]
            container.run_method("scrollIntoView", {"behavior": "smooth"})

    def render_session(self, session: MthSession | None) -> None:
        """Clear and render all turns of the given session (or empty hero)."""
        self.content_column.clear()
        self.navigator.reset()
        self.rendered_turns.clear()
        self._turn_containers.clear()
        self._tool_containers.clear()
        self._tool_cards.clear()
        self._reasoning_rows.clear()
        self._assistant_bubbles.clear()
        self.running_tail = None
        self._hero_container = None
        if session is not None:
            self.workspace_name = session.workspace
        if session is None or not session.turns:
            self.navigator.set_visibility(False)
            self.to_bottom_btn.set_visibility(False)
            self._render_empty_hero()
            return
        for turn in session.turns:
            self.render_turn(turn)

    def render_turn(self, turn: MthTurnItem) -> None:
        """Render a turn card into the timeline and register in navigator."""
        self._hide_hero()
        self.navigator.set_visibility(True)
        self.to_bottom_btn.set_visibility(True)
        self.rendered_turns[turn.turn_id] = turn

        with self.content_column:
            if turn.is_compacted and turn.compaction_summary:
                MthCompactionItem(
                    summary=turn.compaction_summary,
                    folded_count=turn.compaction_folded_count,
                    tokens_saved=turn.tokens_used,
                )

            turn_box = ui.column().classes("w-full gap-3")
            self._turn_containers[turn.turn_id] = turn_box

            with turn_box:
                MthUserBubble(
                    turn=turn,
                    on_fork=self.on_fork_turn,
                    on_edit=self.on_edit_prompt,
                )

                reasoning_text = "\n".join(turn.reasoning) if turn.reasoning else ""
                reasoning_row = MthReasoningRow(
                    initial_thought=reasoning_text,
                    is_running=turn.is_deliberating,
                )
                self._reasoning_rows[turn.turn_id] = reasoning_row

                tools_box = ui.column().classes("w-full gap-2")
                self._tool_containers[turn.turn_id] = tools_box
                for tool in turn.tool_calls:
                    with tools_box:
                        card = create_tool_card(tool)
                        self._tool_cards[tool.call_id] = card

                assistant_bubble = MthAssistantBubble(
                    turn=turn,
                    on_fork=self.on_fork_turn,
                    on_feedback=self.on_feedback,
                )
                self._assistant_bubbles[turn.turn_id] = assistant_bubble

                if turn.deliverables:
                    MthDeliverablesCard(
                        turn.deliverables,
                        on_open_deliverable=self.on_open_deliverable,
                    )

        self.navigator.add_turn_mark(
            turn.turn_id,
            turn.user_text,
            lambda _, tid=turn.turn_id: self.scroll_to_turn(tid),
        )

        self.scroll_to_bottom()

    def add_tool_call(
        self,
        turn_id: str,
        tool: MthToolCallItem,
        on_approve: Callable[[str], Any] | None = None,
        on_veto: Callable[[str], Any] | None = None,
    ) -> MthToolCard | None:
        """Render a live tool call card into an active turn."""
        tools_box = self._tool_containers.get(turn_id)
        if tools_box is None:
            return None
        with tools_box:
            card = create_tool_card(tool, on_approve=on_approve, on_veto=on_veto)
            self._tool_cards[tool.call_id] = card
        self.scroll_to_bottom()
        return card

    def resolve_tool_call(
        self,
        call_id: str,
        result: str,
        status: ToolExecutionStatus = ToolExecutionStatus.COMPLETED,
    ) -> None:
        """Update an existing rendered tool card with its result or error."""
        card = self._tool_cards.get(call_id)
        if card is None:
            return
        if status == ToolExecutionStatus.FAILED:
            card.fail(result)
        else:
            card.complete(result)

    def start_running_tail(self, status_label: str = "Thinking...") -> None:
        """Show active running status tail."""
        self.stop_running_tail()
        with self.content_column:
            self.running_tail = MthRunningTail(status_label=status_label)
        self.scroll_to_bottom()

    def stop_running_tail(self) -> None:
        """Dismiss active running status tail."""
        if self.running_tail:
            self.running_tail.delete()
            self.running_tail = None

    def append_reasoning(self, turn_id: str, thought: str) -> None:
        """Append a thought fragment to a turn's deliberation fold."""
        if turn_id in self.rendered_turns:
            self.rendered_turns[turn_id].reasoning.append(thought)
            if turn_id in self._reasoning_rows:
                self._reasoning_rows[turn_id].append_thought(thought)
                self.scroll_to_bottom()

    def set_reasoning_running(self, turn_id: str, running: bool) -> None:
        """Toggle running status on a turn's deliberation fold."""
        if turn_id in self._reasoning_rows:
            self._reasoning_rows[turn_id].set_running(running)

    def append_assistant_text(self, turn_id: str, text: str) -> None:
        """Append streaming token text to the assistant message."""
        if turn_id in self.rendered_turns:
            self.rendered_turns[turn_id].assistant_text += text
            if turn_id in self._assistant_bubbles:
                self._assistant_bubbles[turn_id].set_content(
                    self.rendered_turns[turn_id].assistant_text
                )
                self.scroll_to_bottom()
