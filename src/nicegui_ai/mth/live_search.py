"""Live-search binding for NiceGUI text inputs.

NiceGUI syncs an input's server-side ``value`` on Quasar's
``update:model-value`` event, not on the raw ``input`` event. A handler
registered only for ``input`` that reads ``element.value`` therefore filters
with the previous (often empty) query and the list never updates as the user
types. Binding both events makes filtering track the synced value; the
handlers are idempotent renders, so a keystroke dispatching both is harmless.
The composer model-picker search already proved this pairing live.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nicegui import ui

__all__ = ["bind_live_search"]


def bind_live_search(
    element: ui.input, handler: Callable[[Any], Any]
) -> ui.input:
    """Invoke *handler* on each keystroke once the input value has synced."""
    element.on("input", handler)
    element.on("update:model-value", handler)
    return element
