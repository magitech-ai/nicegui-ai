"""Browser address validation (pinned dsh parseBrowserAddress behavior).

Rules mirrored from dsh `packages/client/ui-sidebar-browser/src/client/browser/url.ts`
at commit 4b399c39: trim, bounded length, HTTPS for bare hosts, no embedded
credentials, HTTP(S) only, and the host application's own origin is refused.
Loopback services on other ports remain reachable (dev-server previews).
"""

from __future__ import annotations

import re

MAX_BROWSER_URL_LENGTH = 16 * 1024
MAX_BROWSER_HISTORY = 100

_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")
_PORT_LIKE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9.\-]*:[0-9]+(?:[/?#]|$)")


class BrowserAddressError(ValueError):
    """A refused browser address with a stable reason code."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def parse_browser_address(value: str, *, app_origin: str = "") -> str:
    """Normalize *value* into a safe http(s) URL or raise BrowserAddressError."""
    raw = str(value or "").strip()
    if not raw:
        raise BrowserAddressError("empty")
    if len(raw) > MAX_BROWSER_URL_LENGTH:
        raise BrowserAddressError("invalid")
    if _SCHEME_RE.match(raw) and not _PORT_LIKE_RE.match(raw):
        candidate = raw
    else:
        candidate = f"https://{raw}"
    try:
        from urllib.parse import urlsplit, urlunsplit

        parts = urlsplit(candidate)
        if not parts.hostname:
            raise BrowserAddressError(
                "protocol"
                if parts.scheme.lower() not in ("http", "https")
                else "invalid"
            )
        if parts.scheme.lower() not in ("http", "https"):
            raise BrowserAddressError("protocol")
        if parts.username is not None or parts.password is not None:
            raise BrowserAddressError("credentials")
        if app_origin:
            from urllib.parse import urlsplit as _split

            host_parts = _split(app_origin)
            same_port = (parts.port or (443 if parts.scheme == "https" else 80)) == (
                host_parts.port or (443 if host_parts.scheme == "https" else 80)
            )
            same_host = parts.hostname.lower() in {
                (host_parts.hostname or "").lower(),
                "localhost",
                "127.0.0.1",
                "::1",
            }
            if same_host and same_port:
                raise BrowserAddressError("application-origin")
        return urlunsplit(
            (
                parts.scheme.lower(),
                parts.netloc.lower(),
                parts.path or "/",
                parts.query,
                parts.fragment,
            )
        )
    except ValueError as exc:
        if isinstance(exc, BrowserAddressError):
            raise
        raise BrowserAddressError("invalid") from exc
