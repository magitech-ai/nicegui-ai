# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`CONTEXT.md`** at the repo root — the core vocabulary for `nicegui_ai` (AI chat primitives, streaming, tool execution, steering components).
- **`CONTEXT-MAP.md`** at the repo root — maps the three bounded contexts: `nicegui_ai` (Assistant-UI Primitives), `nicegui_ai.antigravity` (Antigravity Desktop Clone), `nicegui_ai.mth` (Magitech Harness UI). Each context has its own `CONTEXT.md`.
- **`docs/adr/`** — one file per decision, `00NN-<slug>.md` (D-series so far: 0001–0005). Read the ADRs that touch the area you're about to work in.
- **Per-context `CONTEXT.md` files**: `src/nicegui_ai/antigravity/CONTEXT.md` and `src/nicegui_ai/mth/CONTEXT.md` for context-scoped vocabulary.

If any of these files don't exist in a *different* repo you're visiting, **proceed silently**. Don't flag their absence; don't suggest creating them upfront. The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) creates them lazily when terms or decisions actually get resolved.

## File structure

Multi-context repo (presence of `CONTEXT-MAP.md` at the root):

```
/
├── CONTEXT.md                          ← core vocabulary (Assistant-UI Primitives)
├── CONTEXT-MAP.md                      ← context index pointing to per-context glossaries
├── docs/adr/                           ← system-wide decisions
│   ├── 0001-unified-action-button-and-queued-messages.md
│   ├── 0002-aimarkdown-first-class-codeblocks.md
│   ├── 0003-ag-ui-streaming-adapters-and-bridge.md
│   ├── 0004-interactive-artifact-viewer-and-turn-branching.md
│   └── 0005-antigravity-subpackage-and-1-to-1-parity.md
├── src/
│   ├── nicegui_ai/                     ← core primitives
│   ├── nicegui_ai/antigravity/         ← Antigravity Desktop Clone
│   │   └── CONTEXT.md                  ← context-scoped vocabulary
│   └── nicegui_ai/mth/                 ← Magitech Harness UI
│       └── CONTEXT.md                  ← context-scoped vocabulary
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in the relevant `CONTEXT.md`. Don't drift to synonyms the glossary explicitly avoids (each entry lists `_Avoid_: …`).

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0005 (antigravity-subpackage-and-1-to-1-parity), but worth reopening because…_

Corrections are append-only: a superseding ADR names the one it replaces and marks it superseded — files are never rewritten in place.