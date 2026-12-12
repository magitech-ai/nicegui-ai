"""Slash-menu Skills section parity (dsh ui-commands + ui-skill).

The `/` popover lists host skills under a Skills group (fuzzy name match,
description, ``User only ·`` prefix when not model-invocable); picking one
inserts a literal ``/name `` invocation replacing the typed query.
"""

from __future__ import annotations

from nicegui import ui

from nicegui_ai.mth.composer import MthComposer

CATALOG = [
    {"name": "adr-cli", "description": "Write ADRs", "modelInvocable": True},
    {"name": "android-cli", "description": "Android CLI help", "modelInvocable": True},
    {"name": "secret-one", "description": "Yours only", "modelInvocable": False},
]


def _texts(element: object) -> list[str]:
    return [
        str(descendant.text)
        for descendant in element.descendants()  # type: ignore[attr-defined]
        if descendant.__class__.__name__ in ("Label", "Button")
    ]


def test_slash_popover_renders_skills_section() -> None:
    with ui.column():
        composer = MthComposer()
        composer.set_skill_catalog(CATALOG)
        composer._render_slash_popover("")
        texts = _texts(composer.slash_popover)
        assert "Commands" in texts
        assert "Skills" in texts
        assert "adr-cli" in texts
        assert "Write ADRs" in texts
        assert "secret-one" in texts
        assert "user-only · Yours only" in texts


def test_slash_popover_query_filters_skills() -> None:
    with ui.column():
        composer = MthComposer()
        composer.set_skill_catalog(CATALOG)
        # The live input handler passes the typed token verbatim ("/secret").
        composer._render_slash_popover("/secret")
        texts = _texts(composer.slash_popover)
        assert "secret-one" in texts
        assert "adr-cli" not in texts


def test_slash_popover_fuzzy_subsequence_ranks_after_prefix() -> None:
    """dsh TextSearchIndex: prefix tier first, then ordered-subsequence fuzzy."""
    with ui.column():
        composer = MthComposer()
        composer.set_skill_catalog(CATALOG)
        composer._render_slash_popover("/adr")
        texts = _texts(composer.slash_popover)
        # "adr" is a prefix of adr-cli but only a subsequence of android-cli.
        assert "adr-cli" in texts
        assert "android-cli" in texts
        assert texts.index("adr-cli") < texts.index("android-cli")
        assert "secret-one" not in texts


def test_insert_skill_replaces_typed_query() -> None:
    with ui.column():
        composer = MthComposer()
        composer.input.set_value("hello /adr")
        composer._insert_skill("adr-cli")
        assert composer.input.value == "hello /adr-cli "
