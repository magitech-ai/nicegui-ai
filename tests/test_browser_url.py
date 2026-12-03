"""Tests for the browser address guard (pinned dsh parseBrowserAddress behavior)."""

from __future__ import annotations

import pytest

from nicegui_ai.mth.browser_url import (
    MAX_BROWSER_URL_LENGTH,
    BrowserAddressError,
    parse_browser_address,
)


def test_bare_host_gets_https() -> None:
    assert parse_browser_address("example.com") == "https://example.com/"
    assert parse_browser_address("localhost:3000") == "https://localhost:3000/"
    assert parse_browser_address("127.0.0.1:8080/path?q=1") == (
        "https://127.0.0.1:8080/path?q=1"
    )


def test_explicit_schemes_and_ports() -> None:
    assert parse_browser_address("http://127.0.0.1:3000/") == ("http://127.0.0.1:3000/")
    assert parse_browser_address("HTTPS://EXAMPLE.COM/A") == "https://example.com/A"


@pytest.mark.parametrize("value", ["", "   "])
def test_empty(value: str) -> None:
    with pytest.raises(BrowserAddressError) as exc:
        parse_browser_address(value)
    assert exc.value.reason == "empty"


@pytest.mark.parametrize(
    "value, reason",
    [
        ("javascript:alert(1)", "protocol"),
        ("file:///etc/passwd", "protocol"),
        ("ws://example.com", "protocol"),
        ("http://user:pass@example.com", "credentials"),
        ("x" * (MAX_BROWSER_URL_LENGTH + 1), "invalid"),
        ("http://", "invalid"),
    ],
)
def test_rejected(value: str, reason: str) -> None:
    with pytest.raises(BrowserAddressError) as exc:
        parse_browser_address(value)
    assert exc.value.reason == reason


def test_application_origin_blocked() -> None:
    with pytest.raises(BrowserAddressError) as exc:
        parse_browser_address(
            "http://127.0.0.1:3080/session", app_origin="http://127.0.0.1:3080"
        )
    assert exc.value.reason == "application-origin"
    # Localhost aliases of the app port are blocked too.
    with pytest.raises(BrowserAddressError) as exc:
        parse_browser_address(
            "http://localhost:3080", app_origin="http://127.0.0.1:3080"
        )
    assert exc.value.reason == "application-origin"
    # A different port on loopback stays reachable (dev servers).
    assert (
        parse_browser_address(
            "http://127.0.0.1:3000", app_origin="http://127.0.0.1:3080"
        )
        == "http://127.0.0.1:3000/"
    )


def test_fragment_and_query_are_preserved() -> None:
    assert parse_browser_address("https://example.com/a?b=1#c") == (
        "https://example.com/a?b=1#c"
    )
