"""Live-search binding regression.

NiceGUI syncs an input's server-side value on Quasar's ``update:model-value``
event, not on the raw ``input`` event. Search handlers registered only for
``input`` therefore filter with a stale (empty) query and the list never
updates as the user types (plugins/shortcuts/session searches were dead live
while direct-handler unit tests stayed green).
"""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth.inspector_drawer import MthFileTree
from nicegui_ai.mth.live_search import bind_live_search


def _listener_types(element: ui.input) -> set[str]:
    return {listener.type for listener in element._event_listeners.values()}


def test_bind_live_search_registers_synced_value_event() -> None:
    with ui.column():
        el = ui.input()
        bind_live_search(el, lambda _e: None)
    types = _listener_types(el)
    assert "input" in types
    assert any(t.startswith("update:model") for t in types)


def test_file_tree_search_uses_live_binding() -> None:
    with ui.column():
        tree = MthFileTree(workspace_root="/ws", on_list_dir=lambda _p: None)
    types = _listener_types(tree.search_input)
    assert any(t.startswith("update:model") for t in types)
