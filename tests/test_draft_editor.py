"""The editor's visible chips must keep exact host text and draft boundaries."""

from types import SimpleNamespace

from nicegui_ai.mth.composer import MthComposer


def test_command_with_input_claims_a_chip_and_preserves_arguments() -> None:
    sent: list[str] = []
    drafts: list[str] = []
    composer = MthComposer(on_send=sent.append, on_draft_change=drafts.append)
    composer.set_command_descriptors(
        [{"name": "feedback", "input": {"hint": "<text>"}, "presentation": "headless"}]
    )
    assert composer.input.props["hints"] == {"/feedback": "<text>"}
    composer.set_text("/fee")
    composer._select_slash_command("/feedback")
    assert sent == []
    assert drafts == ["/feedback "]
    assert composer.input.value == "/feedback "
    assert composer.input.props["completion"]["kind"] == "command"
    composer.input.set_value("/feedback ship this")
    composer._handle_input_change(None)
    assert not composer._slash_popover_open()
    composer._handle_keydown(SimpleNamespace(args={}))
    assert sent == ["/feedback ship this"]
    assert drafts[-1] == ""


def test_file_and_skill_insert_at_caret_without_consuming_other_text() -> None:
    drafts: list[str] = []
    composer = MthComposer(on_draft_change=drafts.append)
    composer.set_skill_catalog([{"name": "review"}])
    composer.set_text("✨  check @ma later")
    composer._handle_input_change(
        SimpleNamespace(args={"offset": len("✨  check @ma"), "afterChip": False})
    )
    composer._settle_ref_entry({"name": "my file.py", "path": "/src/my file.py"}, "")
    assert drafts == ["✨  check @ma later", '✨  check @"/src/my file.py" later']
    assert composer.input.props["completion"]["kind"] == "file"
    assert composer.input.prefix == '✨  check @"/src/my file.py" '
    composer.set_text("✨  check $rev later")
    composer._handle_input_change(
        SimpleNamespace(args={"offset": len("✨  check $rev"), "afterChip": False})
    )
    composer._insert_skill("review")
    assert drafts[-1] == "✨  check $review later"
    assert composer.input.props["completion"]["kind"] == "skill"
    composer.set_text("hello @rel")
    composer._insert_reference("Release notes", kind="session")
    assert drafts[-1] == 'hello @"Release notes" '
    assert composer.input.props["completion"]["kind"] == "session"


def test_caret_motion_and_draft_restore_do_not_persist_edits() -> None:
    changes: list[str] = []
    composer = MthComposer(on_draft_change=changes.append)
    composer.set_text("/goal use $rev later")
    composer._move_caret(
        SimpleNamespace(args={"offset": len("/goal use $rev"), "afterChip": False})
    )
    assert composer._skill_popover_open()
    assert not composer._slash_popover_open()
    composer.set_text("a separate session")
    assert not composer._skill_popover_open()
    assert not changes


def test_hover_preserves_click_targets_until_activation() -> None:
    composer = MthComposer()
    composer.set_skill_catalog([{"name": "one"}, {"name": "two"}])
    composer.set_autocomplete_sources(files=["a", "b"], sessions=["notes"])
    for text, menu, pick in (
        ("/", composer.slash_popover, composer._slash_select),
        ("$", composer.skill_popover, composer._skill_select),
        ("@", composer.ref_popover, composer._ref_select),
    ):
        composer.input.set_value(text)
        composer._handle_input_change(None)
        ids = [row.id for row in menu]
        pick(1)
        assert [row.id for row in menu] == ids
        options = [row for row in menu if row.props.get("role") == "option"]
        assert options[1].props["aria-selected"] == "true"
        assert options[0].props["aria-selected"] == "false"


def test_toolbar_command_keeps_the_draft_as_its_arguments() -> None:
    drafts: list[str] = []
    composer = MthComposer(on_draft_change=drafts.append)
    composer.set_command_descriptors(
        [{"name": "feedback", "input": {"hint": "<text>"}}]
    )
    composer.set_text("Existing  draft\nwith more")
    composer._toggle_slash_commands()
    composer._select_slash_command("/feedback")
    assert drafts == ["/feedback Existing  draft\nwith more"]
    assert composer.input.prefix == "/feedback "


def test_speech_dismisses_skill_menu_before_enter() -> None:
    sent: list[str] = []
    changes: list[str] = []
    composer = MthComposer(on_send=sent.append, on_draft_change=changes.append)
    composer.set_skill_catalog([{"name": "review"}])
    composer.set_text("$rev")
    composer._handle_input_change(None)
    assert composer._skill_popover_open()
    composer.insert_draft("spoken words")
    assert changes[-1] == "$rev spoken words"
    composer._handle_keydown(SimpleNamespace(args={}))
    assert sent == ["$rev spoken words"]


def test_quoting_dismisses_file_suggestions_before_enter() -> None:
    sent: list[str] = []
    composer = MthComposer(on_send=sent.append)
    composer.set_autocomplete_sources(files=["notes.md"])
    composer.set_text("@no")
    composer._handle_input_change(None)
    assert composer._ref_popover_open()
    composer.insert_quote_draft("> context")
    composer._handle_keydown(SimpleNamespace(args={}))
    assert sent == ["@no\n\n> context"]


def test_restore_identical_text_resets_history_after_completion() -> None:
    composer = MthComposer()
    composer.set_text("go")
    composer._insert_skill("review")
    editor = composer.input
    assert editor.value == "go $review "
    assert editor.props["completion"]["caret"] == len(editor.value)
    previous = editor.props["revision"]
    composer.set_text(editor.value)
    assert editor.props["revision"] == previous + 1
    assert editor.props["completion"] is None
    assert editor.caret is None
