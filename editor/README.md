# MthComposer editor

The NiceGUI component in `src/nicegui_ai/mth/draft_editor.js` uses Lexical's
plain-text and history plugins. The wheel serves the browser bundle locally.
Users can run the web and desktop hosts without Node or a CDN.

The editor sends plain text to Python. A file chip can show a filename while
copying and submitting the original path. A command with an `input.hint`
descriptor accepts arguments and shows the hint until typing starts.
Commands without input keep their existing action or dialog.

Use Tab or Enter to choose a suggestion, Shift+Enter for a line break, and
Escape to dismiss suggestions. Backspace beside a command selects it first.
A second Backspace removes it. Undo and redo stay within the current draft.

## Completion events

The host sends the token, start, caret and kind to the editor. Offsets count
Unicode code points in the full plain text. The four chip kinds are
`command`, `skill`, `file` and `session`. A `drill` completion keeps a
directory path editable so the next Tab can descend another level. After
a chip, the caret advances past one new or existing separator.

## Rebuild the browser dependency

When changing Lexical versions, update the three packages together and
commit the lockfile, bundled JS, and MIT notice. Run from the repository root.

```sh
cd editor
npm ci --ignore-scripts
npm run build
cd ..
uv run --locked --with playwright playwright install --with-deps chromium
uv run --locked --with playwright python scripts/check_draft_editor.py
```
