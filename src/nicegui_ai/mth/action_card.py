"""NiceGUI Action Card frame and CommonMark fence stripper for MTH."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from typing import Any

from nicegui import ui

_OPEN_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*(.*?)[ \t]*$")

_ACTION_LABELS: dict[str, tuple[str, str, str]] = {
    "enable-plugin": ("extension", "Enable Plugin", "enable"),
    "enter-worktree": ("account_tree", "Enter Worktree", "enter"),
    "create-automation": ("schedule", "Create Automation", "create"),
}


def _is_closing_fence(line: str, marker_char: str, marker_len: int) -> bool:
    stripped = line.lstrip(" ")
    if len(line) - len(stripped) > 3:
        return False
    tail = stripped.rstrip(" \t")
    return len(tail) >= marker_len and all(ch == marker_char for ch in tail)


def extract_action_card_blocks(
    markdown: str,
) -> tuple[list[dict[str, Any]], str]:
    """Parse valid ``action-card`` blocks and return ``(cards, cleaned_markdown)``."""
    if not markdown:
        return [], markdown
    lines = markdown.splitlines()
    cards: list[dict[str, Any]] = []
    remove_indices: set[int] = set()
    idx = 0
    total = len(lines)
    while idx < total:
        match = _OPEN_FENCE_RE.match(lines[idx])
        if match is None:
            idx += 1
            continue
        marker = match.group(1)
        info = match.group(2).strip()
        marker_char = marker[0]
        marker_len = len(marker)
        if marker_char == "`" and "`" in info:
            # Per CommonMark spec, backtick code fence info strings cannot contain backticks.
            idx += 1
            continue
        start_line = idx
        idx += 1
        body_lines: list[str] = []
        closed = False
        while idx < total:
            if _is_closing_fence(lines[idx], marker_char, marker_len):
                closed = True
                break
            body_lines.append(lines[idx])
            idx += 1
        end_line = idx if closed else total - 1
        if closed and info.split(maxsplit=1)[:1] == ["action-card"]:
            try:
                parsed = json.loads("\n".join(body_lines))
            except (json.JSONDecodeError, ValueError):
                parsed = None
            if (
                isinstance(parsed, dict)
                and isinstance(parsed.get("action"), str)
                and parsed["action"].strip()
                and isinstance(parsed.get("title"), str)
                and parsed["title"].strip()
                and isinstance(parsed.get("brief", ""), str)
                and isinstance(parsed.get("details", {}), dict)
            ):
                cards.append(
                    {
                        "action": parsed["action"].strip(),
                        "title": parsed["title"].strip(),
                        "brief": parsed.get("brief", "").strip(),
                        "details": dict(parsed.get("details", {})),
                    }
                )
                remove_indices.update(range(start_line, end_line + 1))
        idx += 1
    if not remove_indices:
        return cards, markdown
    cleaned = "\n".join(
        line for line_no, line in enumerate(lines) if line_no not in remove_indices
    ).strip()
    return cards, cleaned


def strip_action_card_blocks(markdown: str) -> str:
    """Strip valid ``action-card`` blocks from markdown for clean prose display."""
    _, cleaned = extract_action_card_blocks(markdown)
    return cleaned


class MthActionCard(ui.card):
    """Interactive Action Card frame rendered inside a turn card."""

    def __init__(
        self,
        card_id: str,
        action: str,
        title: str,
        brief: str = "",
        details: Mapping[str, Any] | None = None,
        phase: str = "pending",
        reason: str = "",
        on_act: Callable[[str, str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.card_id = card_id
        self.action = action
        self.card_title = title
        self.brief = brief
        self.details = dict(details or {})
        self.phase = phase
        self.reason = reason
        self.on_act = on_act
        self.classes("w-full mth-elevated rounded-2xl p-3.5 gap-2 my-1.5 shadow-none")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        icon_name, primary_label, primary_verb = _ACTION_LABELS.get(
            self.action, ("bolt", "Run", "run")
        )
        phase_cls = {
            "settled": "mth-ink-pass",
            "dismissed": "mth-ink-muted",
            "refused": "mth-ink-danger",
            "acting": "mth-ink-accent",
        }.get(self.phase, "mth-ink-accent")

        with self:
            with ui.row().classes("w-full items-start justify-between gap-2"):
                with ui.row().classes("items-center gap-2 min-w-0"):
                    ui.icon(icon_name, size="18px").classes("mth-ink-accent shrink-0")
                    with ui.column().classes("gap-0 min-w-0"):
                        ui.label(self.card_title).classes(
                            "text-sm font-semibold mth-ink-primary truncate"
                        )
                        if self.brief:
                            ui.label(self.brief).classes("text-xs mth-ink-secondary")
                ui.label(self.phase.upper()).classes(
                    f"text-[10px] mth-font-mono mth-recessed px-2 py-0.5 rounded-full shrink-0 {phase_cls}"
                )

            if self.details:
                with ui.column().classes(
                    "w-full mth-recessed rounded-xl px-3 py-2 gap-1 text-xs mth-font-mono"
                ):
                    for key, value in self.details.items():
                        rendered = (
                            json.dumps(value)
                            if isinstance(value, (dict, list))
                            else str(value)
                        )
                        with ui.row().classes(
                            "w-full items-start justify-between gap-2"
                        ):
                            ui.label(str(key)).classes("mth-ink-muted shrink-0")
                            ui.label(rendered).classes(
                                "mth-ink-primary break-all text-right"
                            )

            if self.reason:
                ui.label(self.reason).classes("text-xs mth-ink-danger")

            if self.phase in ("pending", "refused"):
                with ui.row().classes("w-full items-center justify-end gap-2 pt-1"):
                    ui.button(
                        "Dismiss",
                        on_click=lambda: self._trigger("dismiss"),
                    ).props("dense flat no-caps size=sm").classes(
                        "mth-btn-neutral px-3 py-1 text-xs"
                    )
                    if self.action in _ACTION_LABELS:
                        ui.button(
                            primary_label,
                            on_click=lambda v=primary_verb: self._trigger(v),
                        ).props("dense unelevated no-caps size=sm").classes(
                            "mth-btn-accent px-3 py-1 text-xs"
                        )

    def _trigger(self, verb: str) -> None:
        self.phase = "acting"
        self._build_ui()
        if self.on_act is not None:
            self.on_act(self.card_id, verb)

    def set_decision(
        self, phase: str, *, reason: str = "", details: Mapping[str, Any] | None = None
    ) -> None:
        """Update card decision status and repaint."""
        self.phase = phase
        self.reason = reason
        if details is not None:
            self.details.update(dict(details))
        self._build_ui()


__all__ = [
    "MthActionCard",
    "extract_action_card_blocks",
    "strip_action_card_blocks",
]
