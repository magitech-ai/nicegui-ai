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

## Rebuild the browser dependency

When changing Lexical versions, update the three packages together and
commit the lockfile, bundled JS, and MIT notice. Run from the repository root.

```sh
cd editor
npm ci --ignore-scripts
npm run build
cd ..
uv run --locked --with playwright playwright install chromium
uv run --locked --with playwright python scripts/check_draft_editor.py
```
