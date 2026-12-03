"""Bounded browser history with revision-tagged loads (dsh parity)."""

from __future__ import annotations

from .browser_url import MAX_BROWSER_HISTORY


class BrowserNavigation:
    """Small state machine mirroring dsh's BrowserNavigation.

    Loads carry a revision; a second load at the same revision marks the
    address ``unknown`` until reload returns to the last known URL. History
    is bounded and a new navigation discards the forward stack.
    """

    def __init__(self) -> None:
        self._stack: list[str] = []
        self._index = -1
        self._revision = 0
        self._unknown = False

    @property
    def url(self) -> str | None:
        """The last known address, or None in the unknown state."""
        if self._unknown:
            return None
        return self._stack[self._index] if self._index >= 0 else None

    @property
    def can_go_back(self) -> bool:
        return not self._unknown and self._index > 0

    @property
    def can_go_forward(self) -> bool:
        return not self._unknown and 0 <= self._index < len(self._stack) - 1

    def navigate(self, url: str) -> int:
        """Load *url*; returns the new load revision."""
        if self._stack and self._index < len(self._stack) - 1:
            del self._stack[self._index + 1 :]
        self._stack.append(url)
        if len(self._stack) > MAX_BROWSER_HISTORY:
            del self._stack[: len(self._stack) - MAX_BROWSER_HISTORY]
        self._index = len(self._stack) - 1
        self._unknown = False
        self._revision += 1
        return self._revision

    def back(self) -> str | None:
        if not self.can_go_back:
            return None
        self._index -= 1
        self._revision += 1
        return self._stack[self._index]

    def forward(self) -> str | None:
        if not self.can_go_forward:
            return None
        self._index += 1
        self._revision += 1
        return self._stack[self._index]

    def reload(self) -> int:
        """Return the last known address to a known state at a new revision."""
        self._unknown = False
        self._revision += 1
        return self._revision

    def mark_unknown(self, revision: int) -> None:
        """Record that a load at *revision* could not be resolved."""
        if revision == self._revision:
            self._unknown = True

    def recent_urls(self, limit: int = 8) -> list[str]:
        """Most recently used addresses, newest first and deduplicated."""
        seen: list[str] = []
        for url in reversed(self._stack):
            if url not in seen:
                seen.append(url)
            if len(seen) >= limit:
                break
        return seen
