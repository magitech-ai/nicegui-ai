"""Slash-command catalog consumed by the composer popover."""

from .state import MthCommandItem

DEFAULT_COMMANDS: list[MthCommandItem] = [
    MthCommandItem(
        token="/model",
        name="Model & Effort",
        description="Switch model and reasoning effort for this session",
        category="Settings",
        badge="Model",
    ),
    MthCommandItem(
        token="/plan",
        name="Plan Mode",
        description="Switch to Planning mode before taking action",
        category="Workflows",
        badge="Ctrl+P",
    ),
    MthCommandItem(
        token="/goal",
        name="Goal Mode",
        description="Autonomous long-running execution until objective is met",
        category="Workflows",
        badge="Goal",
    ),
    MthCommandItem(
        token="/compact",
        name="Compact",
        description="Compact session history and prune oversized tool results",
        category="Context",
        badge="Fold",
    ),
    MthCommandItem(
        token="/permission",
        name="Permission Preset",
        description="Configure execution authorization preset",
        category="Settings",
        badge="Preset",
    ),
    MthCommandItem(
        token="/export",
        name="Export Log",
        description="Export full session event trace to JSON",
        category="Session",
        badge="JSON",
    ),
    MthCommandItem(
        token="/help",
        name="Help & Shortcuts",
        description="Display harness documentation and shortcuts",
        category="General",
        badge="Info",
    ),
]
