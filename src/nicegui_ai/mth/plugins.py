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
    MthUiPlugin("automations", "Automation tasks", "schedule", _render_automations),
    MthUiPlugin("liveshare", "Liveshare", "share", _render_liveshare, "more"),
)


def builtins() -> tuple[MthUiPlugin, ...]:
    """Entry-point provider for the built-in MTH navigation plugins."""
    return BUILTIN_UI_PLUGINS
