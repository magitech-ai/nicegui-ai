"""Tests for the browser navigation state machine (dsh parity)."""

from __future__ import annotations

from nicegui_ai.mth.browser_navigation import (
    MAX_BROWSER_HISTORY,
    BrowserNavigation,
)


def test_navigate_back_forward_and_reload() -> None:
    nav = BrowserNavigation()
    assert nav.url is None
    assert not nav.can_go_back and not nav.can_go_forward
    assert nav.navigate("https://a.example/") == 1
    assert nav.navigate("https://b.example/") == 2
    assert nav.url == "https://b.example/"
    assert nav.can_go_back and not nav.can_go_forward
    assert nav.back() == "https://a.example/"
    assert nav.can_go_forward
    assert nav.forward() == "https://b.example/"
    assert not nav.can_go_forward
    assert nav.reload() > 2  # a new revision for the same URL
    assert nav.url == "https://b.example/"


def test_unknown_url_state_disables_history_until_reload() -> None:
    nav = BrowserNavigation()
    nav.navigate("https://a.example/")
    nav.navigate("https://b.example/")
    nav.mark_unknown(2)
    assert nav.url is None  # last known URL is suppressed until reload
    assert not nav.can_go_back and not nav.can_go_forward
    assert nav.back() is None
    assert nav.forward() is None
    assert nav.reload() == 3
    assert nav.url == "https://b.example/"
    assert nav.can_go_back


def test_history_is_bounded() -> None:
    nav = BrowserNavigation()
    for i in range(MAX_BROWSER_HISTORY + 10):
        nav.navigate(f"https://example.com/{i}")
    count = 0
    while nav.can_go_back:
        nav.back()
        count += 1
    assert count == MAX_BROWSER_HISTORY - 1
    assert nav.url == "https://example.com/10"


def test_new_navigation_truncates_forward_stack() -> None:
    nav = BrowserNavigation()
    nav.navigate("https://a.example/")
    nav.navigate("https://b.example/")
    nav.back()
    assert nav.can_go_forward
    nav.navigate("https://c.example/")
    assert not nav.can_go_forward
    assert nav.url == "https://c.example/"


def test_recent_urls_for_previously_opened() -> None:
    nav = BrowserNavigation()
    nav.navigate("https://a.example/")
    nav.navigate("https://b.example/")
    nav.navigate("https://a.example/")
    assert nav.recent_urls() == ["https://a.example/", "https://b.example/"]
