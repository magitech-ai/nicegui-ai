"""Specialized Tool Card components styled with Magitech (01 · Spark) + DSH tokens."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from nicegui import ui

from .state import MthToolCallItem, ToolExecutionStatus


class MthToolCard(ui.card):
    """Base visual card presenting tool execution lifecycle, parameters, and approval gates."""

    def __init__(
        self,
        tool_item: MthToolCallItem,
        on_approve: Callable[[str], Any] | None = None,
        on_veto: Callable[[str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.tool_item = tool_item
        self.on_approve = on_approve
        self.on_veto = on_veto

        self.classes("w-full mth-elevated rounded-xl p-3 my-1 text-sm shadow-none")
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("terminal", size="xs").classes("mth-ink-accent")
                    ui.label(self.tool_item.name).classes(
                        "mth-font-mono font-semibold mth-ink-primary"
                    )

                self.status_badge = ui.badge(
                    self.tool_item.status.value.replace("_", " ").title(),
                ).classes(
                    f"text-[10px] uppercase mth-font-mono {self._get_status_badge_class()}"
                )

            with ui.expansion("Arguments", icon="code").classes(
                "w-full text-xs mth-ink-secondary mt-1"
            ):
                args_text = json.dumps(self.tool_item.args, indent=2)
                ui.code(args_text, language="json").classes(
                    "w-full mth-recessed text-xs mth-font-mono rounded-lg"
                )

            self.approval_container = ui.row().classes(
                "w-full items-center justify-end gap-2 mt-2"
            )
            self._render_approval_controls()

            self.output_container = ui.column().classes("w-full mt-2")
            self._render_output()

    def _get_status_badge_class(self) -> str:
        match self.tool_item.status:
            case ToolExecutionStatus.PENDING:
                return "mth-badge-neutral"
            case ToolExecutionStatus.AWAITING_APPROVAL:
                return "mth-badge-warn"
            case ToolExecutionStatus.EXECUTING:
                return "mth-badge-accent"
            case ToolExecutionStatus.COMPLETED:
                return "mth-badge-pass"
            case ToolExecutionStatus.FAILED:
                return "mth-badge-danger"

    def _get_status_color(self) -> str:
        return self._get_status_badge_class()

    def _sync_status_badge(self, label: str) -> None:
        self.status_badge.set_text(label)
        self.status_badge.classes(
            replace=f"text-[10px] uppercase mth-font-mono {self._get_status_badge_class()}"
        )

    def _render_approval_controls(self) -> None:
        self.approval_container.clear()
        if (
            self.tool_item.approval_required
            and self.tool_item.status == ToolExecutionStatus.AWAITING_APPROVAL
        ):
            with self.approval_container:
                ui.label("Authorization required:").classes(
                    "text-xs mth-ink-warn mr-auto mth-font-mono"
                )
                ui.button("Approve", on_click=self.approve).props(
                    "dense no-caps size=sm"
                ).classes("mth-btn-accent px-3")
                ui.button("Veto", on_click=self.veto).props(
                    "dense no-caps flat size=sm"
                ).classes("mth-ink-danger")

    def _render_output(self) -> None:
        self.output_container.clear()
        if self.tool_item.result:
            with self.output_container:
                ui.label("Result:").classes("text-xs mth-ink-secondary mth-font-mono")
                ui.code(self.tool_item.result).classes(
                    "w-full mth-recessed text-xs mth-font-mono rounded-lg p-2"
                )
        elif self.tool_item.error:
            with self.output_container:
                ui.label("Error:").classes("text-xs mth-ink-danger mth-font-mono")
                ui.code(self.tool_item.error).classes(
                    "w-full mth-recessed mth-ink-danger text-xs mth-font-mono rounded-lg p-2"
                )

    def approve(self) -> None:
        """Trigger tool approval."""
        self.tool_item.approved = True
        self.tool_item.status = ToolExecutionStatus.EXECUTING
        self._sync_status_badge("Executing")
        self._render_approval_controls()
        if self.on_approve:
            self.on_approve(self.tool_item.call_id)

    def veto(self) -> None:
        """Trigger tool veto."""
        self.tool_item.approved = False
        self.tool_item.status = ToolExecutionStatus.FAILED
        self.tool_item.error = "Execution vetoed by user"
        self._sync_status_badge("Failed")
        self._render_approval_controls()
        self._render_output()
        if self.on_veto:
            self.on_veto(self.tool_item.call_id)

    def complete(self, result: str) -> None:
        """Mark tool call complete with output."""
        self.tool_item.status = ToolExecutionStatus.COMPLETED
        self.tool_item.result = result
        self._sync_status_badge("Completed")
        self._render_approval_controls()
        self._render_output()

    def fail(self, error: str) -> None:
        """Mark tool call failed with error message."""
        self.tool_item.status = ToolExecutionStatus.FAILED
        self.tool_item.error = error
        self._sync_status_badge("Failed")
        self._render_approval_controls()
        self._render_output()


class BashToolCard(MthToolCard):
    """Specialized tool card rendering terminal command execution with stdout/stderr."""

    def __init__(
        self,
        tool_item: MthToolCallItem,
        on_approve: Callable[[str], Any] | None = None,
        on_veto: Callable[[str], Any] | None = None,
    ) -> None:
        self.command = str(tool_item.args.get("command", ""))
        self.cwd = str(tool_item.args.get("cwd", ""))
        self.exit_code: int | None = None
        super().__init__(tool_item, on_approve=on_approve, on_veto=on_veto)

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("terminal", size="xs").classes("mth-ink-accent")
                    ui.label("$ " + self.command).classes(
                        "mth-font-mono font-semibold mth-ink-primary truncate max-w-md"
                    )
                self.status_badge = ui.badge(
                    self.tool_item.status.value.replace("_", " ").title(),
                ).classes(
                    f"text-[10px] uppercase mth-font-mono {self._get_status_badge_class()}"
                )

            if self.cwd:
                ui.label(f"cwd: {self.cwd}").classes(
                    "text-[11px] mth-ink-muted mth-font-mono mt-0.5"
                )

            self.approval_container = ui.row().classes(
                "w-full items-center justify-end gap-2 mt-2"
            )
            self._render_approval_controls()

            self.output_container = ui.column().classes("w-full mt-2")
            self._render_output()

    def set_output(self, output: str, exit_code: int = 0) -> None:
        """Update terminal output and exit code."""
        self.exit_code = exit_code
        if exit_code == 0:
            self.complete(output)
        else:
            self.fail(output)


class FileMutationToolCard(MthToolCard):
    """Specialized tool card displaying file edits and code diffs."""

    def __init__(
        self,
        tool_item: MthToolCallItem,
        on_approve: Callable[[str], Any] | None = None,
        on_veto: Callable[[str], Any] | None = None,
    ) -> None:
        self.file_path = str(
            tool_item.args.get("path")
            or tool_item.args.get("file_path")
            or "unnamed_file"
        )
        self.diff_content = str(
            tool_item.args.get("diff") or tool_item.args.get("new_string") or ""
        )
        super().__init__(tool_item, on_approve=on_approve, on_veto=on_veto)

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("description", size="xs").classes("mth-ink-accent")
                    ui.label(self.file_path).classes(
                        "mth-font-mono font-semibold mth-ink-primary truncate"
                    )
                self.status_badge = ui.badge(
                    self.tool_item.status.value.replace("_", " ").title(),
                ).classes(
                    f"text-[10px] uppercase mth-font-mono {self._get_status_badge_class()}"
                )

            if self.diff_content:
                with ui.expansion("View Diff", icon="difference").classes(
                    "w-full text-xs mth-ink-secondary mt-2"
                ):
                    ui.code(self.diff_content, language="diff").classes(
                        "w-full mth-recessed text-xs mth-font-mono rounded-lg"
                    )

            self.approval_container = ui.row().classes(
                "w-full items-center justify-end gap-2 mt-2"
            )
            self._render_approval_controls()

            self.output_container = ui.column().classes("w-full mt-2")
            self._render_output()


class AskQuestionToolCard(MthToolCard):
    """Specialized card presenting interactive user questions, choices, and inputs."""

    def __init__(
        self,
        tool_item: MthToolCallItem,
        on_answer: Callable[[dict[str, Any]], Any] | None = None,
        on_skip: Callable[[str], Any] | None = None,
    ) -> None:
        self.question_text = str(tool_item.args.get("question", ""))
        self.options = list(tool_item.args.get("options", []))
        self.on_answer = on_answer
        self.on_skip = on_skip
        self.selected_options: list[str] = []
        super().__init__(tool_item)

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("help_outline", size="xs").classes("mth-ink-warn")
                    ui.label("Clarification Request").classes(
                        "font-semibold mth-ink-warn text-xs uppercase"
                    )
                self.status_badge = ui.badge(
                    self.tool_item.status.value.replace("_", " ").title(),
                ).classes(
                    f"text-[10px] uppercase mth-font-mono {self._get_status_badge_class()}"
                )

            ui.label(self.question_text).classes(
                "text-sm mth-ink-primary font-medium my-2"
            )

            if self.options:
                with ui.column().classes("w-full gap-1 pl-2 mb-2"):
                    for opt in self.options:
                        ui.checkbox(
                            opt,
                            on_change=lambda e, o=opt: self._handle_toggle(o, e.value),
                        ).props("dense size=sm").classes("text-xs mth-ink-primary")

            self.custom_input = (
                ui.input(placeholder="Custom clarification (optional)")
                .props("dense outlined")
                .classes("w-full text-xs mth-ink-primary")
            )

            with ui.row().classes("w-full justify-end gap-2 mt-2"):
                ui.button(
                    "Skip",
                    on_click=self.skip_question,
                ).props("dense flat no-caps size=sm").classes("mth-btn-neutral px-3")
                ui.button(
                    "Submit Answer",
                    on_click=lambda: self.submit_answer(
                        selected=self.selected_options,
                        custom=self.custom_input.value or "",
                    ),
                ).props("dense unelevated no-caps size=sm").classes(
                    "mth-btn-accent px-3"
                )

            self.approval_container = ui.row().classes(
                "w-full items-center justify-end gap-2 mt-2"
            )
            self.output_container = ui.column().classes("w-full mt-2")

    def _handle_toggle(self, option: str, checked: bool) -> None:
        if checked and option not in self.selected_options:
            self.selected_options.append(option)
        elif not checked and option in self.selected_options:
            self.selected_options.remove(option)

    def submit_answer(self, selected: list[str], custom: str = "") -> None:
        """Submit the selected answer back to the agent loop."""
        answer_payload = {"selected": selected, "custom": custom}
        self.complete(json.dumps(answer_payload))
        if self.on_answer:
            self.on_answer(answer_payload)

    def skip_question(self) -> None:
        """Skip clarification request."""
        self.complete(json.dumps({"skipped": True}))
        if self.on_skip:
            self.on_skip(self.tool_item.call_id)
        elif self.on_answer:
            self.on_answer({"skipped": True})


class ReadToolCard(MthToolCard):
    """Specialized card for read-only inspection tools."""

    def __init__(
        self,
        tool_item: MthToolCallItem,
        on_approve: Callable[[str], Any] | None = None,
        on_veto: Callable[[str], Any] | None = None,
    ) -> None:
        self.target_path = str(
            tool_item.args.get("path")
            or tool_item.args.get("file_path")
            or tool_item.args.get("directory")
            or tool_item.args.get("query")
            or ""
        )
        super().__init__(tool_item, on_approve=on_approve, on_veto=on_veto)

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("visibility", size="xs").classes("mth-ink-pass")
                    ui.label(f"{self.tool_item.name}: {self.target_path}").classes(
                        "mth-font-mono font-semibold mth-ink-primary truncate max-w-md"
                    )
                self.status_badge = ui.badge(
                    self.tool_item.status.value.replace("_", " ").title(),
                ).classes(
                    f"text-[10px] uppercase mth-font-mono {self._get_status_badge_class()}"
                )

            self.approval_container = ui.row().classes(
                "w-full items-center justify-end gap-2 mt-2"
            )
            self._render_approval_controls()

            self.output_container = ui.column().classes("w-full mt-2")
            self._render_output()


class MthApprovalPanel(ui.card):
    """Composer takeover and inline approval flow."""

    def __init__(
        self,
        call_id: str,
        tool_name: str,
        reason: str | None = None,
        command_detail: str | None = None,
        on_allow: Callable[[str], Any] | None = None,
        on_reject: Callable[[str], Any] | None = None,
        on_allow_session: Callable[[str], Any] | None = None,
        digest: str | None = None,
    ) -> None:
        super().__init__()
        self.call_id = call_id
        self.tool_name = tool_name
        self.reason = reason or f"Authorization required for {tool_name}"
        self.command_detail = command_detail
        self.on_allow = on_allow
        self.on_reject = on_reject
        self.on_allow_session = on_allow_session
        self.digest = digest
        self.answered = False

        self.classes(
            "w-full mth-elevated rounded-2xl p-3 flex flex-col gap-2 my-1"
        ).style("border-color: var(--mg-status-warn-fg);")
        self._build_ui()

    def _build_ui(self) -> None:
        with self:
            with ui.row().classes("w-full items-center justify-between"):
                with ui.row().classes("items-center gap-2"):
                    self.dot = (
                        ui.element("div")
                        .classes("w-2 h-2 rounded-full animate-pulse")
                        .style(
                            f"background: {'var(--mg-status-pass-fg)' if self.answered else 'var(--mg-status-warn-fg)'};"
                        )
                    )
                    self.strip_label = ui.label(
                        "Answered" if self.answered else "Waiting for approval"
                    ).classes("text-xs font-semibold mth-ink-warn")

                with ui.row().classes("items-center gap-1.5"):
                    if self.digest:
                        ui.label(self.digest[:19]).classes(
                            "mth-font-mono text-[10px] mth-recessed px-2 py-0.5 rounded-full mth-ink-muted"
                        )
                    ui.label(self.tool_name).classes(
                        "mth-font-mono text-[10px] mth-recessed px-2 py-0.5 rounded-full mth-ink-secondary"
                    )

            ui.label(self.reason).classes("text-xs font-medium mth-ink-primary")

            if self.command_detail:
                ui.code(self.command_detail).classes(
                    "w-full mth-recessed text-xs mth-font-mono rounded-lg p-2 overflow-x-auto"
                )

            self.action_row = ui.row().classes(
                "w-full items-center justify-end gap-2 pt-1"
            )
            with self.action_row:
                self.reject_btn = (
                    ui.button("Reject", on_click=self.reject)
                    .props("dense no-caps flat size=sm")
                    .classes("mth-btn-neutral mth-ink-danger px-3")
                )
                self.session_allow_btn = (
                    ui.button("Allow Session", on_click=self.allow_session)
                    .props("dense no-caps flat size=sm")
                    .classes("mth-btn-neutral mth-ink-primary px-3")
                )
                self.allow_btn = (
                    ui.button("Allow Once", on_click=self.allow)
                    .props("dense no-caps unelevated size=sm")
                    .classes("mth-btn-accent px-4")
                )

    def allow(self) -> None:
        """Trigger one-time authorization for the pending tool execution."""
        if self.answered:
            return
        self.answered = True
        self.strip_label.text = "Allowed"
        self.dot.style("background: var(--mg-status-pass-fg);")
        self.reject_btn.disable()
        self.session_allow_btn.disable()
        self.allow_btn.disable()
        if self.on_allow:
            self.on_allow(self.call_id)

    def allow_session(self) -> None:
        """Trigger session-scoped authorization for the pending tool execution."""
        if self.answered:
            return
        self.answered = True
        self.strip_label.text = "Allowed for session"
        self.dot.style("background: var(--mg-status-pass-fg);")
        self.reject_btn.disable()
        self.session_allow_btn.disable()
        self.allow_btn.disable()
        if self.on_allow_session:
            self.on_allow_session(self.call_id)
        elif self.on_allow:
            self.on_allow(self.call_id)

    def reject(self) -> None:
        """Veto execution of the pending tool."""
        if self.answered:
            return
        self.answered = True
        self.strip_label.text = "Rejected"
        self.dot.style("background: var(--mg-status-danger-fg);")
        self.reject_btn.disable()
        self.session_allow_btn.disable()
        self.allow_btn.disable()
        if self.on_reject:
            self.on_reject(self.call_id)


def create_tool_card(
    tool: MthToolCallItem,
    on_approve: Callable[[str], Any] | None = None,
    on_veto: Callable[[str], Any] | None = None,
    on_answer: Callable[[dict[str, Any]], Any] | None = None,
) -> MthToolCard:
    """Factory creating specialized or generic MthToolCard based on tool signature."""
    name = tool.name.lower()
    if name in ("bash", "run_command", "shell"):
        return BashToolCard(tool_item=tool, on_approve=on_approve, on_veto=on_veto)
    if name in ("edit_file", "write_file", "apply_diff"):
        return FileMutationToolCard(
            tool_item=tool, on_approve=on_approve, on_veto=on_veto
        )
    if name in ("ask_question", "ask_user_question", "confirm", "prompt_user"):
        return AskQuestionToolCard(tool_item=tool, on_answer=on_answer)
    if name in ("read_file", "list_directory", "search", "search_web"):
        return ReadToolCard(tool_item=tool, on_approve=on_approve, on_veto=on_veto)
    return MthToolCard(tool_item=tool, on_approve=on_approve, on_veto=on_veto)
