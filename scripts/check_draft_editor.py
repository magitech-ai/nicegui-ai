"""Exercise the packaged editor in Chromium with real NiceGUI events.

Run with `uv run --locked --with playwright python scripts/check_draft_editor.py`.
"""

import shutil
import socket
import subprocess
import sys
from pathlib import Path
from time import monotonic, sleep

from nicegui import ui
from playwright.sync_api import Page, expect, sync_playwright

from nicegui_ai.mth.composer import MthComposer
from nicegui_ai.mth.theme import setup_mth_theme


@ui.page("/")
def demo() -> None:
    setup_mth_theme("light")
    with ui.column().classes("w-full h-screen justify-end items-center"):
        sent = ui.label().classes("sent")
        draft = ui.label().classes("draft")
        ui.button("Seed draft", on_click=lambda: composer.set_text("seeded"))
        composer = MthComposer(on_send=sent.set_text, on_draft_change=draft.set_text)
        composer.set_command_descriptors(
            [
                {
                    "name": "feedback",
                    "description": "Record feedback",
                    "input": {"hint": "<message>"},
                }
            ]
        )
        composer.set_autocomplete_sources(
            files=["src/my file.py", "README.md"], sessions=["Release notes"]
        )
        composer.set_skill_catalog(
            [{"name": "review"}, {"name": "report"}]
            + [{"name": f"task-{i}"} for i in range(20)]
        )
        ui.button(
            "Restore",
            on_click=lambda: composer.set_text('See @"src/my file.py" and $review'),
        )
        ui.button("Focus draft", on_click=lambda: composer.input.run_method("focus"))


def check(page: Page) -> None:
    editor = page.get_by_role("textbox", name="Message")
    menu = page.get_by_role("listbox")
    chip = editor.locator("[data-composer-chip]")
    command = editor.locator('[data-composer-chip="command"]')
    page.evaluate("""() => {
        window.leakedKeys = [];
        document.addEventListener('keydown', e => {
            if (e.key === 'x' && !e.ctrlKey) window.leakedKeys.push(e.key);
        });
    }""")
    seed = page.get_by_role("button", name="Seed draft")
    for mode in ("tab", "pointer", "host"):
        seed.click()
        expect(editor).to_have_text("seeded")
        expect(editor).not_to_be_focused()
        if mode == "tab":
            seed.press("Tab")
        elif mode == "pointer":
            editor.click(position={"x": 7, "y": 14})
        else:
            page.get_by_role("button", name="Focus draft").click()
        expect(editor).to_be_focused()
        page.keyboard.type("XY")
        expected = "XYseeded" if mode == "pointer" else "seededXY"
        expect(page.locator(".draft")).to_have_text(expected)
    editor.fill("$task")
    expect(menu.get_by_role("option")).to_have_count(20)
    for _ in range(10):
        editor.press("ArrowDown")
    active = menu.get_by_role("option", selected=True)
    expect(active).to_contain_text("$task-10")
    expect(active).to_be_in_viewport(ratio=0.9)
    editor.press("Escape")
    editor.fill("check")
    editor.press("x")
    expect(page.locator(".draft")).to_have_text("checkx")
    assert page.evaluate("window.leakedKeys") == []
    editor.fill("/fee")
    menu.get_by_text("/feedback", exact=True).wait_for()
    editor.press("Tab")
    expect(command).to_have_text("/feedback")
    expect(editor.locator("p")).to_have_attribute("data-hint", "<message>")
    expect(page.locator(".sent")).to_be_empty()
    editor.press_sequentially("check $re")
    expect(editor.locator("p")).not_to_have_attribute("data-hint", "<message>")
    expect(menu.get_by_text("$review", exact=True)).to_be_visible()
    editor.press("ArrowDown")
    expect(menu.get_by_role("option", selected=True)).to_contain_text("$report")
    editor.press("Enter")
    expect(chip).to_have_text(["/feedback", "$report"])
    editor.press_sequentially("at @my")
    menu.get_by_text("my file.py", exact=True).click()
    expect(chip).to_have_text(["/feedback", "$report", "@my file.py"])
    editor.press("Control+z")
    expect(editor).to_contain_text("@my")
    expect(chip).to_have_count(2)
    editor.press("Control+Shift+z")
    expect(chip).to_have_count(3)
    editor.press("Shift+Enter")
    editor.press_sequentially("tomorrow")
    editor.press("Control+a")
    editor.press("Control+c")
    text = '/feedback check $report at @"src/my file.py" \ntomorrow'
    page.wait_for_function(
        "async s => (await navigator.clipboard.readText()) === s", arg=text
    )
    editor.press("End")
    editor.press("Enter")
    expect(page.locator(".sent")).to_have_text(text)
    assert page.locator(".sent").text_content() == text
    expect(chip).to_have_count(0)
    editor.press("Control+z")
    expect(editor).to_have_attribute("data-empty", "")

    editor.fill("✨  check @my later")
    editor.press("Control+ArrowLeft")
    editor.press("ArrowLeft")
    expect(menu.get_by_text("my file.py", exact=True)).to_be_visible()
    editor.press("Tab")
    expect(chip).to_have_text("@my file.py")
    editor.press_sequentially("and ")
    expect(page.locator(".draft")).to_have_text('✨  check @"src/my file.py" and later')
    editor.press("End")
    editor.press_sequentially(" @Rel")
    menu.get_by_text("@Release notes", exact=True).click()
    expect(editor.locator('[data-composer-chip="session"]')).to_have_text(
        "@Release notes"
    )
    page.get_by_role("button", name="Restore").click()
    expect(chip).to_have_text(["@my file.py", "$review"])
    editor.press("Control+z")
    expect(chip).to_have_text(["@my file.py", "$review"])

    editor.press("Control+a")
    editor.press_sequentially("/feedback ")
    expect(command).to_have_count(1)
    editor.press("Backspace")
    editor.press("Backspace")
    expect(command).to_have_attribute("data-selected", "")
    expect(menu).to_have_count(0)
    editor.press("Backspace")
    expect(chip).to_have_count(0)
    literal = "mail a@b $HOME <script> & $5"
    page.evaluate("text => navigator.clipboard.writeText(text)", literal)
    editor.press("Control+v")
    expect(page.locator(".draft")).to_have_text(literal)
    expect(menu).to_have_count(0)
    expect(chip).to_have_count(0)
    expect(editor.locator("script")).to_have_count(0)
    editor.press("Shift+Enter")
    editor.press_sequentially("$re")
    expect(menu).to_be_visible()
    editor.press("Escape")
    expect(menu).to_have_count(0)
    editor.press("Tab")
    expect(editor).not_to_be_focused()


def main() -> None:
    host = "127.0.0.1"
    with socket.socket() as sock:
        sock.bind((host, 0))
        port = sock.getsockname()[1]
    with subprocess.Popen([sys.executable, str(Path(__file__)), str(port)]) as process:
        try:
            deadline = monotonic() + 40
            while process.poll() is None and monotonic() < deadline:
                with socket.socket() as probe:
                    if probe.connect_ex((host, port)) == 0:
                        break
                sleep(0.1)
            else:
                raise RuntimeError("Editor probe did not start")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=shutil.which("chromium")
                )
                page = browser.new_page(
                    permissions=["clipboard-read", "clipboard-write"]
                )
                errors = []
                page.on("pageerror", errors.append)
                page.goto(f"http://{host}:{port}/")
                check(page)
                assert not errors, errors
                browser.close()
        finally:
            process.terminate()
    print("Lexical composer checks passed")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        ui.run(host="127.0.0.1", port=int(sys.argv[1]), show=False, reload=False)
    else:
        main()
