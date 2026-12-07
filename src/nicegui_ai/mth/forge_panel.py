"""Worktrees & GitHub Forge panel for MthInspectorDrawer."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from nicegui import ui


class MthForgePanel(ui.column):
    """Displays git checkout, sibling worktrees, dirty state, and GitHub PR/CI checks."""

    def __init__(
        self,
        on_refresh: Callable[[], Any] | None = None,
        on_create_worktree: Callable[[str, str], Any] | None = None,
        on_enter_worktree: Callable[[str], Any] | None = None,
        on_exit_worktree: Callable[[bool], Any] | None = None,
        on_remove_worktree: Callable[[str], Any] | None = None,
        on_rerun_checks: Callable[[int | None], Any] | None = None,
    ) -> None:
        super().__init__()
        self.on_refresh = on_refresh
        self.on_create_worktree = on_create_worktree
        self.on_enter_worktree = on_enter_worktree
        self.on_exit_worktree = on_exit_worktree
        self.on_remove_worktree = on_remove_worktree
        self.on_rerun_checks = on_rerun_checks
        self.state: dict[str, Any] = {}
        self.classes("w-full flex-grow p-3 overflow-y-auto gap-2.5")
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            with ui.row().classes(
                "w-full items-center justify-between pb-2 border-b mth-border-seam"
            ):
                with ui.row().classes("items-center gap-1.5"):
                    ui.icon("account_tree", size="16px").classes("mth-ink-accent")
                    ui.label("Worktrees & GitHub Forge").classes(
                        "text-xs font-semibold mth-ink-primary"
                    )
                if self.on_refresh is not None:
                    ui.button(icon="refresh", on_click=self.on_refresh).props(
                        "dense flat round size=xs"
                    ).classes("mth-ink-secondary").tooltip("Refresh forge & worktrees")

            if not self.state:
                ui.label("No repository state loaded yet.").classes(
                    "text-xs mth-ink-muted py-4"
                )
                return

            if self.state.get("error"):
                ui.label(str(self.state["error"])).classes(
                    "text-xs mth-ink-danger mth-font-mono"
                )

            # 1. Active checkout card
            branch = str(self.state.get("branch") or "detached")
            is_wt = bool(self.state.get("isWorktree"))
            repo_root = str(self.state.get("repositoryRoot") or "")
            with ui.card().classes(
                "w-full mth-elevated rounded-xl p-3 gap-1.5 shadow-none"
            ):
                with ui.row().classes("w-full items-center justify-between gap-2"):
                    ui.label(branch).classes(
                        "mth-font-mono text-xs font-semibold mth-ink-primary truncate"
                    )
                    ui.label("WORKTREE" if is_wt else "MAIN").classes(
                        "text-[10px] mth-font-mono mth-recessed mth-ink-accent px-2 py-0.5 rounded-full"
                    )
                if repo_root:
                    ui.label(repo_root).classes(
                        "mth-font-mono text-[11px] mth-ink-secondary truncate"
                    )
                if is_wt and self.on_exit_worktree is not None:
                    exit_cb = self.on_exit_worktree
                    with ui.row().classes("w-full justify-end gap-1.5 pt-1"):
                        ui.button(
                            "Exit Worktree",
                            on_click=lambda cb=exit_cb: cb(False),
                        ).props("dense flat no-caps size=xs").classes(
                            "mth-btn-neutral px-2.5 py-1 text-[11px]"
                        )

            # 2. Dirty files
            dirty = list(self.state.get("dirty") or [])
            with ui.card().classes(
                "w-full mth-elevated rounded-xl p-3 gap-1 shadow-none"
            ):
                ui.label(f"Dirty State ({len(dirty)})").classes(
                    "text-xs font-semibold mth-ink-secondary"
                )
                if not dirty:
                    ui.label("Clean working tree").classes("text-[11px] mth-ink-muted")
                else:
                    for item in dirty[:15]:
                        with ui.row().classes(
                            "w-full items-center justify-between text-[11px] mth-font-mono"
                        ):
                            ui.label(str(item.get("path", ""))).classes(
                                "mth-ink-primary truncate flex-grow"
                            )
                            ui.label(str(item.get("status", ""))).classes(
                                "mth-ink-warn shrink-0"
                            )
                    if len(dirty) > 15:
                        ui.label(f"+{len(dirty) - 15} more").classes(
                            "text-[10px] mth-ink-muted"
                        )

            # 3. Sibling worktrees + creator
            worktrees = list(self.state.get("worktrees") or [])
            with ui.card().classes(
                "w-full mth-elevated rounded-xl p-3 gap-2 shadow-none"
            ):
                ui.label(f"Worktrees ({len(worktrees)})").classes(
                    "text-xs font-semibold mth-ink-secondary"
                )
                if self.on_create_worktree is not None:
                    slug_in = (
                        ui.input(placeholder="slug (e.g. feat-fix)")
                        .props("dense outlined")
                        .classes("w-full text-xs mth-font-mono")
                    )
                    base_in = (
                        ui.input(placeholder="base ref (optional, e.g. origin/main)")
                        .props("dense outlined")
                        .classes("w-full text-xs mth-font-mono")
                    )

                    def _create() -> None:
                        slug = str(slug_in.value or "").strip()
                        base_ref = str(base_in.value or "").strip()
                        if slug and self.on_create_worktree is not None:
                            self.on_create_worktree(slug, base_ref)

                    ui.button("Create & Enter", on_click=_create).props(
                        "dense unelevated no-caps size=xs"
                    ).classes("mth-btn-accent px-3 py-1 text-[11px] self-end")

                for wt in worktrees:
                    wt_path = str(wt.get("path", ""))
                    wt_branch = str(wt.get("branch") or wt_path)
                    with ui.row().classes(
                        "w-full items-center justify-between gap-1.5 mth-recessed rounded-lg px-2 py-1.5"
                    ):
                        with ui.column().classes("gap-0 min-w-0 flex-grow"):
                            ui.label(wt_branch).classes(
                                "text-[11px] mth-font-mono mth-ink-primary truncate"
                            )
                            ui.label(wt_path).classes(
                                "text-[10px] mth-font-mono mth-ink-muted truncate"
                            )
                        with ui.row().classes("items-center gap-1 shrink-0"):
                            if self.on_enter_worktree is not None and not wt.get(
                                "isCurrent"
                            ):
                                enter_cb = self.on_enter_worktree
                                ui.button(
                                    "Enter",
                                    on_click=lambda _, p=wt_path, cb=enter_cb: cb(p),
                                ).props("dense flat no-caps size=xs").classes(
                                    "text-[10px] mth-ink-accent"
                                )
                            if self.on_remove_worktree is not None and not wt.get(
                                "isMain"
                            ):
                                rem_cb = self.on_remove_worktree
                                ui.button(
                                    "Remove",
                                    on_click=lambda _, p=wt_path, cb=rem_cb: cb(p),
                                ).props("dense flat no-caps size=xs").classes(
                                    "text-[10px] mth-ink-danger"
                                )

            # 4. Pull Request & CI checks
            pr = self.state.get("pullRequest")
            with ui.card().classes(
                "w-full mth-elevated rounded-xl p-3 gap-1.5 shadow-none"
            ):
                ui.label("GitHub Pull Request").classes(
                    "text-xs font-semibold mth-ink-secondary"
                )
                if not isinstance(pr, Mapping):
                    msg = (
                        "gh CLI unavailable"
                        if self.state.get("ghAvailable") is False
                        else "No open PR for current branch"
                    )
                    ui.label(msg).classes("text-[11px] mth-ink-muted")
                else:
                    pr_num = pr.get("number")
                    ui.label(f"#{pr_num} {pr.get('title', '')}").classes(
                        "text-xs font-semibold mth-ink-primary"
                    )
                    meta = f"{pr.get('state', '')} · {pr.get('mergeable', '')} · {pr.get('reviewDecision') or 'REVIEW_PENDING'}"
                    ui.label(meta).classes(
                        "text-[11px] mth-font-mono mth-ink-secondary"
                    )
                    checks = list(pr.get("checks") or [])
                    for chk in checks[:12]:
                        conclusion = str(
                            chk.get("conclusion") or chk.get("status") or "PENDING"
                        )
                        cls = (
                            "mth-ink-pass"
                            if conclusion.upper() in ("SUCCESS", "NEUTRAL", "SKIPPED")
                            else (
                                "mth-ink-danger"
                                if conclusion.upper()
                                in ("FAILURE", "ERROR", "CANCELLED")
                                else "mth-ink-warn"
                            )
                        )
                        with ui.row().classes(
                            "w-full items-center justify-between text-[11px] mth-font-mono"
                        ):
                            ui.label(str(chk.get("name", "check"))).classes(
                                "mth-ink-primary truncate flex-grow"
                            )
                            ui.label(conclusion).classes(f"shrink-0 {cls}")
                    if len(checks) > 12:
                        ui.label(f"+{len(checks) - 12} more").classes(
                            "text-[10px] mth-ink-muted"
                        )
                    if self.on_rerun_checks is not None and pr_num is not None:
                        rerun_cb = self.on_rerun_checks
                        ui.button(
                            "Rerun Failed Checks",
                            on_click=lambda n=int(pr_num), cb=rerun_cb: cb(n),
                        ).props("dense flat no-caps size=xs").classes(
                            "mth-btn-neutral px-2.5 py-1 text-[11px] self-end mt-1"
                        )

    def set_state(self, state: Mapping[str, Any]) -> None:
        """Update displayed worktree & forge snapshot and repaint."""
        self.state = dict(state)
        self._build_ui()


__all__ = ["MthForgePanel"]
