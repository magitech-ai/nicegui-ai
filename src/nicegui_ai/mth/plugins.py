"""Composable UI plugin registry for the Magitech Harness web shell."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from importlib.metadata import entry_points
from typing import TYPE_CHECKING, Any

from nicegui import ui

from .brand import PRODUCT_NAME

if TYPE_CHECKING:
    from .app import MthApp


UI_PLUGIN_ENTRY_POINT = "nicegui_ai.mth.ui_plugins"
UiRender = Callable[[Any, ui.column], None]


@dataclass(frozen=True)
class MthUiPlugin:
    """One navigable MTH UI surface contributed by a plugin."""

    id: str
    title: str
    icon: str
    render: UiRender
    section: str = "primary"


class MthUiPluginRegistry:
    """Registry and entry-point discovery boundary for MTH UI surfaces."""

    def __init__(self) -> None:
        self._plugins: dict[str, MthUiPlugin] = {}

    def register(self, plugin: MthUiPlugin) -> None:
        self._plugins[plugin.id] = plugin

    def unregister(self, plugin_id: str) -> None:
        self._plugins.pop(plugin_id, None)

    def get(self, plugin_id: str) -> MthUiPlugin | None:
        return self._plugins.get(plugin_id)

    def navigation(self, section: str | None = None) -> list[MthUiPlugin]:
        plugins = list(self._plugins.values())
        if section is not None:
            plugins = [plugin for plugin in plugins if plugin.section == section]
        return plugins

    def discover(self) -> list[MthUiPlugin]:
        discovered: list[MthUiPlugin] = []
        for entry_point in entry_points(group=UI_PLUGIN_ENTRY_POINT):
            try:
                provider = entry_point.load()
                items: Any = provider()
                if isinstance(items, MthUiPlugin):
                    items = (items,)
                if isinstance(items, Iterable):
                    for item in items:
                        if isinstance(item, MthUiPlugin):
                            self.register(item)
                            discovered.append(item)
            except Exception:
                continue
        return discovered


class MthPluginCatalogPanel(ui.column):
    """Read-only catalog of registered UI plugins."""

    def __init__(self, plugins: Iterable[MthUiPlugin]) -> None:
        super().__init__()
        self.plugins = list(plugins)
        self.classes("w-full max-w-[980px] mx-auto gap-2")
        self._build_ui()

    def set_plugins(self, plugins: Iterable[MthUiPlugin]) -> None:
        self.plugins = list(plugins)
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            if not self.plugins:
                ui.label("No UI extensions registered").classes(
                    "text-xs mth-ink-muted py-8 text-center w-full"
                )
                return
            for plugin in self.plugins:
                with ui.row().classes(
                    "w-full items-center justify-between gap-3 px-4 py-3 mth-recessed rounded-2xl"
                ):
                    with ui.row().classes("items-center gap-3 min-w-0"):
                        ui.icon(plugin.icon, size="18px").classes(
                            "mth-ink-accent shrink-0"
                        )
                        with ui.column().classes("gap-0 min-w-0"):
                            ui.label(plugin.title).classes(
                                "text-sm font-medium mth-ink-primary"
                            )
                            ui.label(plugin.id).classes(
                                "text-[11px] mth-font-mono mth-ink-muted truncate"
                            )
                    ui.label("Available").classes("text-xs mth-ink-muted px-3")


class MthAutomationPanel(ui.column):
    """Scheduled-task component with pause, resume, and delete actions."""

    def __init__(
        self,
        tasks: list[dict[str, Any]] | None = None,
        on_change: Callable[[dict[str, Any], str], Any] | None = None,
    ) -> None:
        super().__init__()
        self.tasks = list(tasks or [])
        self.on_change = on_change
        self.classes("w-full gap-2")
        self._build_ui()

    def set_tasks(self, tasks: list[dict[str, Any]]) -> None:
        self.tasks = list(tasks)
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            if not self.tasks:
                with ui.column().classes(
                    "w-full py-10 items-center gap-2 mth-recessed rounded-2xl"
                ):
                    ui.icon("schedule", size="32px").classes("mth-ink-muted")
                    ui.label("No automations yet").classes(
                        "text-sm font-medium mth-ink-primary"
                    )
                    ui.label(
                        "Create a recurring task to keep work moving in the background."
                    ).classes("text-xs mth-ink-muted")
                return
            for task in self.tasks:
                status = str(task.get("status", "active"))
                with ui.row().classes(
                    "w-full items-center justify-between gap-3 px-4 py-3 mth-recessed rounded-2xl"
                ):
                    with ui.column().classes("gap-0 min-w-0"):
                        ui.label(str(task.get("title", "Automation"))).classes(
                            "text-sm font-medium mth-ink-primary"
                        )
                        ui.label(str(task.get("prompt", ""))).classes(
                            "text-xs mth-ink-muted truncate max-w-[620px]"
                        )
                    with ui.row().classes("items-center gap-1"):
                        ui.label(status).classes(
                            "text-[10px] mth-font-mono mth-recessed px-2 py-1 rounded-lg mth-ink-secondary"
                        )
                        action = "resume" if status == "paused" else "pause"
                        ui.button(
                            action.title(),
                            on_click=lambda t=task, a=action: self._change_task(t, a),
                        ).props("dense flat no-caps size=sm").classes("mth-btn-neutral")
                        ui.button(
                            icon="delete",
                            on_click=lambda t=task: self._change_task(t, "delete"),
                        ).props("dense flat round size=sm").classes("mth-ink-danger")

    def _change_task(self, task: dict[str, Any], action: str) -> None:
        if action == "delete":
            self.tasks = [item for item in self.tasks if item is not task]
        else:
            task["status"] = "paused" if action == "pause" else "active"
        if self.on_change:
            self.on_change(task, action)
        self._build_ui()


class MthLivesharePanel(ui.column):
    """Active Liveshare records and removal controls."""

    def __init__(
        self,
        shares: list[dict[str, Any]] | None = None,
        on_remove: Callable[[dict[str, Any]], Any] | None = None,
    ) -> None:
        super().__init__()
        self.shares = list(shares or [])
        self.on_remove = on_remove
        self.classes("w-full gap-3")
        self._build_ui()

    def set_shares(self, shares: list[dict[str, Any]]) -> None:
        self.shares = list(shares)
        self._build_ui()

    def _build_ui(self) -> None:
        self.clear()
        with self:
            if not self.shares:
                ui.label("No active shared sessions").classes(
                    "text-xs mth-ink-muted py-2"
                )
                return
            for share in self.shares:
                with ui.row().classes(
                    "w-full items-center justify-between gap-3 px-4 py-4 mth-recessed rounded-2xl"
                ):
                    with ui.column().classes("gap-0"):
                        ui.label(str(share.get("title", "Shared session"))).classes(
                            "text-sm font-medium mth-ink-primary"
                        )
                        ui.label(str(share.get("link", ""))).classes(
                            "text-xs mth-font-mono mth-ink-muted"
                        )
                    ui.button(
                        "Stop sharing",
                        icon="link_off",
                        on_click=lambda s=share: self._remove_share(s),
                    ).props("dense flat no-caps size=sm").classes("mth-btn-neutral")

    def _remove_share(self, share: dict[str, Any]) -> None:
        self.shares = [item for item in self.shares if item is not share]
        if self.on_remove:
            self.on_remove(share)
        self._build_ui()


def _render_plugins(app: MthApp, container: ui.column) -> None:
    with container:
        ui.label("Registered UI extensions").classes(
            "w-full max-w-[980px] mx-auto text-xs font-semibold mth-ink-secondary mb-2"
        )
        MthPluginCatalogPanel(app.ui_plugins.navigation())


def _render_automations(app: MthApp, container: ui.column) -> None:
    del app
    with container:
        with ui.column().classes(
            "w-full max-w-[980px] mx-auto items-center gap-2 py-10 mth-recessed rounded-2xl"
        ):
            ui.icon("schedule", size="32px").classes("mth-ink-muted")
            ui.label(
                f"Automation management needs a connected {PRODUCT_NAME} host"
            ).classes("text-sm font-medium mth-ink-primary")
            ui.label(
                "Run magi-web or connect this UI to a host to manage scheduled tasks."
            ).classes("text-xs mth-ink-muted text-center")


def _render_liveshare(app: MthApp, container: ui.column) -> None:
    del app
    with container:
        with ui.column().classes(
            "w-full max-w-[980px] mx-auto items-center gap-2 py-10 mth-recessed rounded-2xl"
        ):
            ui.icon("share", size="32px").classes("mth-ink-muted")
            ui.label(f"Liveshare needs a connected {PRODUCT_NAME} host").classes(
                "text-sm font-medium mth-ink-primary"
            )
            ui.label(
                "Run magi-web or connect this UI to a host to create and manage shares."
            ).classes("text-xs mth-ink-muted text-center")


BUILTIN_UI_PLUGINS = (
    MthUiPlugin("plugins", "Plugins", "extension", _render_plugins),
    MthUiPlugin("automations", "Automations", "schedule", _render_automations),
    MthUiPlugin("liveshare", "Liveshare", "share", _render_liveshare, "more"),
)


def builtins() -> tuple[MthUiPlugin, ...]:
    """Entry-point provider for the built-in MTH navigation plugins."""
    return BUILTIN_UI_PLUGINS
