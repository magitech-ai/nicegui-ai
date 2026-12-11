"""Animas-mounted UI bundles for the MTH NiceGUI shell."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from importlib.metadata import entry_points
from typing import Any

from animas import Context, Fiber, Service

from .plugins import MthUiPlugin, MthUiPluginRegistry

UiProvider = Callable[[Context, MthUiPluginRegistry], Iterable[MthUiPlugin]]
UI_BUNDLE_ENTRY_POINT = "nicegui_ai.ui_bundles"


@dataclass(frozen=True)
class MthUiBundle:
    """A declarative set of UI components mounted atomically."""

    id: str
    title: str
    providers: tuple[UiProvider, ...]
    description: str = ""
    experimental: bool = False
    enabled: bool = True


class MthUiBundleService(Service):
    """Mount and dispose UI bundle components through Animas fibers."""

    def __init__(
        self,
        ctx: Context,
        registry: MthUiPluginRegistry,
    ) -> None:
        super().__init__(ctx, "mth-ui-bundles")
        self.registry = registry
        self._bundles: dict[str, MthUiBundle] = {}
        self._mounted: dict[str, tuple[MthUiBundle, tuple[Fiber, ...]]] = {}
        self._direct_plugins: dict[str, tuple[MthUiPlugin, ...]] = {}
        ctx.reflect.provide("mth.uiBundles", self, None)

    def register(self, bundle: MthUiBundle) -> None:
        self._bundles[bundle.id] = bundle

    def unregister(self, bundle_id: str) -> None:
        self._bundles.pop(bundle_id, None)

    def list_bundles(self) -> tuple[MthUiBundle, ...]:
        return tuple(self._bundles.values())

    def mount(self, bundle_id: str) -> tuple[Fiber, ...]:
        bundle = self._bundles.get(bundle_id)
        if bundle is None:
            raise KeyError(bundle_id)
        if bundle_id in self._mounted:
            return self._mounted[bundle_id][1]

        fibers: list[Fiber] = []
        direct_plugins: list[MthUiPlugin] = []
        for provider in bundle.providers:
            plugins = tuple(provider(self.ctx, self.registry))
            for plugin in plugins:
                self.registry.register(plugin)
                direct_plugins.append(plugin)
            fiber = self.ctx.use(
                _register_ui_provider_cleanup,
                {"plugins": plugins, "registry": self.registry},
            )
            fibers.append(fiber)
        self._direct_plugins[bundle_id] = tuple(direct_plugins)
        self._mounted[bundle_id] = (bundle, tuple(fibers))
        return tuple(fibers)

    async def unmount(self, bundle_id: str) -> bool:
        mounted = self._mounted.pop(bundle_id, None)
        if mounted is None:
            return False
        for plugin in self._direct_plugins.pop(bundle_id, ()):
            if self.registry.get(plugin.id) is plugin:
                self.registry.unregister(plugin.id)
        _, fibers = mounted
        for fiber in reversed(fibers):
            await fiber.dispose()
        return True

    def mounted_ids(self) -> tuple[str, ...]:
        return tuple(self._mounted)

    async def reconcile(self, enabled_ids: Iterable[str]) -> tuple[str, ...]:
        """Mount enabled bundles and unmount bundles outside the enablement set."""
        enabled = set(enabled_ids)
        for bundle_id in tuple(self._mounted):
            if bundle_id not in enabled:
                await self.unmount(bundle_id)
        for bundle_id in enabled:
            bundle = self._bundles.get(bundle_id)
            if bundle is not None and bundle.enabled:
                self.mount(bundle_id)
        return tuple(sorted(self._mounted))


def _register_ui_provider_cleanup(
    ctx: Context,
    config: dict[str, Any],
) -> Any:
    plugins = config["plugins"]
    registry = config["registry"]

    def unregister() -> None:
        for plugin in plugins:
            if registry.get(plugin.id) is plugin:
                registry.unregister(plugin.id)

    return ctx.effect(lambda: unregister)


def apply_mth_ui_bundles(
    ctx: Context,
    *,
    registry: MthUiPluginRegistry,
    bundles: Iterable[MthUiBundle] = (),
) -> MthUiBundleService:
    existing = ctx.get("mth-ui-bundles", None, strict=False)
    if existing is not None:
        if not isinstance(existing, MthUiBundleService):
            raise TypeError("mth-ui-bundles is provided by an unexpected service")
        return existing
    service = MthUiBundleService(ctx, registry)
    for bundle in bundles:
        service.register(bundle)
    return service


def builtin_mth_ui_bundles() -> tuple[MthUiBundle, ...]:
    """Entry-point provider for the built-in MTH UI bundle."""
    from .plugins import BUILTIN_UI_PLUGINS

    def provider(ctx: Context, registry: MthUiPluginRegistry) -> Iterable[MthUiPlugin]:
        del ctx, registry
        return BUILTIN_UI_PLUGINS

    return (
        MthUiBundle(
            id="magimoire-base-ui",
            title="Magimoire Base UI",
            description="Base chat and plugin navigation; host surfaces are mounted separately.",
            providers=(provider,),
        ),
    )


def discover_mth_ui_bundles() -> tuple[MthUiBundle, ...]:
    """Discover declarative UI bundle entry-point providers."""
    discovered: list[MthUiBundle] = []
    for entry_point in entry_points(group=UI_BUNDLE_ENTRY_POINT):
        try:
            provider = entry_point.load()
            items = provider()
            if isinstance(items, MthUiBundle):
                items = (items,)
            if isinstance(items, Iterable):
                for item in items:
                    if isinstance(item, MthUiBundle):
                        discovered.append(item)
        except Exception:
            continue
    return tuple(discovered)


__all__ = [
    "MthUiBundle",
    "MthUiBundleService",
    "UI_BUNDLE_ENTRY_POINT",
    "apply_mth_ui_bundles",
    "builtin_mth_ui_bundles",
    "discover_mth_ui_bundles",
]
