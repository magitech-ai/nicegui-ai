"""@-mention drill-in parity (dsh ui-reference).

Lazy per-directory listings via an injected host lister, breadcrumb header
only after a drill pick, folder settle (absolute, trailing slash) vs drill
(chevron/crumb, menu stays open), quoted tokens hide sessions, quiet
per-domain failure, and the legacy static list without a lister.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from nicegui import app, ui
from nicegui.testing import User

from nicegui_ai.mth.composer import MthComposer
from nicegui_ai.mth.draft_editor import DraftEditor

app.config.add_run_config(
    reload=False,
    title="probe",
    viewport="width=device-width",
    dark=True,
    language=None,
    binding_refresh_interval=0.1,
    reconnect_timeout=3.0,
    message_history_length=100,
    tailwind=True,
    unocss="mini",
    prod_js=True,
    show_welcome_message=False,
    markdown=False,
    favicon=None,
)

TREE: dict[str, list[dict[str, Any]]] = {
    "": [
        {"name": "src", "type": "directory", "target": {"displayPath": "/ws/src"}},
        {
            "name": "README.md",
            "type": "file",
            "target": {"displayPath": "/ws/README.md"},
        },
        {
            "name": "my file.txt",
            "type": "file",
            "target": {"displayPath": "/ws/my file.txt"},
        },
        {"name": "", "type": "file", "target": {}},
        {"name": "bare.txt", "type": "file"},
    ],
    "src": [
        {
            "name": "main.py",
            "type": "file",
            "target": {"displayPath": "/ws/src/main.py"},
        },
        {"name": "local.py", "type": "file"},
        {
            "name": "utils",
            "type": "directory",
            "target": {"displayPath": "/ws/src/utils"},
        },
    ],
    "src/utils": [
        {
            "name": "helper.py",
            "type": "file",
            "target": {"displayPath": "/ws/src/utils/helper.py"},
        }
    ],
}


async def _lister(dir_rel: str) -> list[dict[str, Any]]:
    return [dict(entry) for entry in TREE.get(dir_rel, [])]


async def _flush() -> None:
    for _ in range(3):
        await asyncio.sleep(0)


def _all_text(user: User) -> str:
    parts: list[str] = []
    for query in (ui.label, ui.button, ui.html, ui.code):
        try:
            elements = list(user.find(query).elements)
        except AssertionError:
            continue
        for element in elements:
            for attr in ("text", "content"):
                value = getattr(element, attr, None)
                if isinstance(value, str):
                    parts.append(value)
            props = getattr(element, "_props", {})
            if isinstance(props, dict) and isinstance(props.get("text"), str):
                parts.append(props["text"])
    return "\n".join(parts)


_PROBE: list[MthComposer] = []


@ui.page("/at-drill-probe")
def _probe() -> None:
    composer = MthComposer()
    composer.set_file_lister(_lister)
    composer.set_autocomplete_sources(sessions=["web-session"])
    _PROBE.append(composer)
    ui.label("at-drill-probe")


@pytest.fixture
async def at_gui() -> AsyncIterator[tuple[User, MthComposer]]:
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            user = User(client)
            await user.open("/at-drill-probe")
            yield user, _PROBE[-1]


async def test_root_listing_renders_after_fetch(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer._render_ref_popover("")
    await _flush()
    content = _all_text(user)
    assert "src/" in content
    assert "README.md" in content
    assert "bare.txt" in content
    assert "Sessions" in content
    assert "@web-session" in content


async def test_drill_shows_crumbs_children_and_hides_sessions(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value("@")
        composer._drill_ref_to("src")
    await _flush()
    assert composer.input.value == "@src/"
    content = _all_text(user)
    assert "Workspace" in content
    assert "main.py" in content
    assert "utils/" in content
    assert "Sessions" not in content


async def test_crumb_back_to_root_restores_sessions(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value("@")
        composer._drill_ref_to("src/utils")
    await _flush()
    assert "helper.py" in _all_text(user)
    with user:
        composer._drill_ref_to("")
    assert composer.input.value == "@"
    await _flush()
    content = _all_text(user)
    assert "Sessions" in content
    assert "README.md" in content


async def test_typed_path_has_no_crumbs_but_shows_parent(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value("@src/ma")
        composer._render_ref_popover("src/ma")
    await _flush()
    texts = _texts_of(composer)
    assert "main.py" in texts
    assert "Workspace" not in texts
    assert "src" in texts


async def test_settle_file_uses_absolute_display_path(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value("@src/ma")
        composer._render_ref_popover("src/ma")
    await _flush()
    entry = next(e for e in composer._ref_cache["src"] if e["name"] == "main.py")
    with user:
        composer._settle_ref_entry(entry, "src")
    assert composer.input.value == "@/ws/src/main.py "


async def test_settle_folder_trailing_slash_and_relative_fallback(
    at_gui: Any,
) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value("@sr")
        composer._settle_ref_entry(
            {"name": "src", "type": "directory", "path": "/ws/src"}, ""
        )
    assert composer.input.value == "@/ws/src/ "
    with user:
        composer.input.set_value("@src/lo")
        composer._render_ref_popover("src/lo")
    await _flush()
    entry = next(e for e in composer._ref_cache["src"] if e["name"] == "local.py")
    with user:
        composer._settle_ref_entry(entry, "src")
    assert composer.input.value == "@src/local.py "


async def test_settle_quotes_paths_with_spaces(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value("@my")
        composer._settle_ref_entry(
            {"name": "my file.txt", "type": "file", "path": "/ws/my file.txt"}, ""
        )
    assert composer.input.value == '@"/ws/my file.txt" '


async def test_quoted_token_hides_sessions(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value('@"src')
        composer._render_ref_popover('"src')
    await _flush()
    content = _all_text(user)
    assert "src/" in content
    assert "Sessions" not in content


async def test_fetch_failure_is_quiet_per_domain(at_gui: Any) -> None:
    user, composer = at_gui

    async def failing(dir_rel: str) -> list[dict[str, Any]]:
        raise RuntimeError("host down")

    with user:
        composer.set_file_lister(failing)
        composer.input.set_value("@")
        composer._render_ref_popover("")
    await _flush()
    content = _all_text(user)
    assert "Loading…" not in content
    assert "Sessions" in content
    assert "Workspace files" in content


async def test_generation_guard_skips_stale_render(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value("@src/")
        composer._render_ref_popover("src/")
        composer._reset_ref_state()
    await _flush()
    content = _all_text(user)
    assert "Loading…" in content
    assert "src" in composer._ref_cache


async def test_closed_quote_token_deactivates_popover(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value('@"src" done')
        composer._handle_input_change(None)
    assert not composer._ref_cache
    assert not composer._ref_drilled


async def test_quoted_drill_keeps_quote(at_gui: Any) -> None:
    user, composer = at_gui
    with user:
        composer.input.set_value('@"sr')
        composer._drill_ref_to("src")
    assert composer.input.value == '@"src/'
    with user:
        composer.input.set_value('@"sr')
        composer._drill_ref_to("")
    assert composer.input.value == '@"'


async def test_chevron_and_crumb_clicks_drive_drill(at_gui: Any) -> None:
    user, composer = at_gui
    user.find(DraftEditor).trigger("update:modelValue", "@").trigger(
        "edited", {"offset": 1, "afterChip": False}
    )
    await _flush()
    assert "src/" in _all_text(user)
    user.find(marker="ref-drill").click()
    await _flush()
    assert composer.input.value == "@src/"
    assert "Workspace" in _all_text(user)
    user.find(marker="ref-crumb-root").click()
    await _flush()
    assert composer.input.value == "@"


def test_static_mode_without_lister() -> None:
    with ui.column():
        composer = MthComposer()
        composer.set_autocomplete_sources(
            files=["src/main.py", "README.md"], sessions=["web-session"]
        )
        composer.input.set_value("@ma")
        composer._render_ref_popover("ma")
        texts = _texts_of(composer)
        assert "main.py" in texts
        assert "src" in texts
        composer._settle_ref_entry(
            {"name": "src/main.py", "type": "file", "path": "src/main.py"}, ""
        )
        assert composer.input.value == "@src/main.py "


def _texts_of(composer: MthComposer) -> list[str]:
    return [
        str(descendant.text)
        for descendant in composer.ref_popover.descendants()
        if descendant.__class__.__name__ in ("Label", "Button")
        and getattr(descendant, "text", "")
    ]


def test_parse_and_span_helpers() -> None:
    parse = MthComposer._parse_ref_query
    assert parse("") == (False, "", "")
    assert parse("src/ma") == (False, "src", "ma")
    assert parse('"my file') == (True, "", "my file")
    assert parse('"src/utils/he') == (True, "src/utils", "he")
    assert parse('"src"') == (True, "", "src")

    with ui.column():
        composer = MthComposer()
        span = composer._active_ref_span
        assert span("hello") is None
        assert span("mail a@b") is None
        assert span("say @src/ma") == (4, False)
        assert span('say @"my file') == (4, True)
        assert span('say @"src" done') is None
        assert span('say @"src"') == (4, True)
        assert span('say @"src" ') is None  # A settled chip ends the query.
        assert span("two words") is None


def test_drill_and_settle_without_token_are_noops() -> None:
    with ui.column():
        composer = MthComposer()
        composer.set_file_lister(_lister)
        composer.input.set_value("hello")
        composer._drill_ref_to("src")
        assert composer.input.value == "hello"
        composer._settle_ref_entry(
            {"name": "main.py", "type": "file", "path": "/ws/main.py"}, ""
        )
        assert composer.input.value == "hello"
        composer._settle_ref_entry({"name": "", "type": "file", "path": ""}, "")
        assert composer.input.value == "hello"


def test_ensure_listing_without_lister_is_noop() -> None:
    with ui.column():
        composer = MthComposer()
        composer._ensure_ref_listing("src")
        assert composer._ref_cache == {}


def test_no_running_loop_leaves_loading_state() -> None:
    with ui.column():
        composer = MthComposer()
        composer.set_file_lister(_lister)
        composer.input.set_value("@")
        composer._render_ref_popover("")
        assert "Loading…" in _texts_of(composer)
