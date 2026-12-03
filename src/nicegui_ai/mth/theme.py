"""MTH visual styling tokens: Magitech (01 · Spark) palette + DSH rounded layout tokens."""

from __future__ import annotations

from nicegui import core, ui

from .brand import favicon_data_url

MTH_THEME_CSS = """
:root {
  /* Magitech (01 · Spark) Dark Theme Defaults (Carbon Obsidian) */
  --mg-surface-canvas: #0D0C0F;
  --mg-surface-elevated: #151319;
  --mg-surface-recessed: #1B1821;
  --mg-surface-seam: #2A2633;
  --mg-border-interactive: #75707D;
  --mg-ink-primary: #F5F2EB;
  --mg-ink-secondary: #A19BA8;
  --mg-ink-muted: #8C8694;
  --mg-accent-primary: #E85D35;
  --mg-accent-hover: #F07854;
  --mg-accent-active: #F59275;
  --mg-ink-on-accent: #0D0C0F;
  --mg-accent-solar: #F7C844;
  --mg-accent-solar-text: #F7C844;
  --mg-status-pass-fg: #4AA896;
  --mg-status-warn-fg: #F7C844;
  --mg-status-danger-fg: #F06A6A;
  --mg-spark-ember: #E85D35;
  --mg-spark-solar: #F7C844;
  --mg-spark-eye: #0D0C0F;
  --q-primary: #E85D35 !important;

  /* DSH-equivalent structural aliases mapped to Magitech tokens */
  --dsw-alias-bg-base: var(--mg-surface-canvas);
  --dsw-alias-bg-layer-1: var(--mg-surface-elevated);
  --dsw-alias-bg-layer-2: var(--mg-surface-recessed);
  --dsw-alias-bg-layer-3: #221E2A;
  --dsw-specific-sidebar-fill: var(--mg-surface-elevated);
  --dsw-specific-input-major: var(--mg-surface-elevated);
  --dsw-specific-bubble: var(--mg-surface-recessed);
  --dsw-alias-card-fill: var(--mg-surface-elevated);
  --dsw-alias-card-hover: var(--mg-surface-recessed);
  --dsw-alias-markdown-code-block: var(--mg-surface-recessed);
  --dsw-menu-surface-fill: rgba(21, 19, 25, 0.96);
  --dsw-menu-backdrop-filter: blur(24px) saturate(130%);
  --dsw-alias-bg-mask-1: rgba(13, 12, 15, 0.64);

  --dsw-alias-label-primary: var(--mg-ink-primary);
  --dsw-alias-label-secondary: var(--mg-ink-secondary);
  --dsw-alias-label-tertiary: var(--mg-ink-muted);
  --dsw-alias-label-caption: var(--mg-ink-muted);

  --dsw-alias-border-l1: rgba(255, 255, 255, 0.05);
  --dsw-alias-border-l2: var(--mg-surface-seam);
  --dsw-alias-border-l3: var(--mg-surface-seam);
  --dsw-alias-border-l4: var(--mg-border-interactive);

  --dsw-alias-state-business-primary: var(--mg-accent-primary);
  --dsw-alias-link: var(--mg-accent-primary);
  --dsw-alias-state-success: var(--mg-status-pass-fg);
  --dsw-alias-state-warn: var(--mg-status-warn-fg);
  --dsw-alias-state-error: var(--mg-status-danger-fg);
  --dsw-alias-state-done: var(--mg-accent-solar);

  --dsw-alias-file-diff-added-bg: rgba(74, 168, 150, 0.16);
  --dsw-alias-file-diff-deleted-bg: rgba(240, 106, 106, 0.16);

  /* Unified DSH Radius Scale (retained for rounded DSH chrome parity) */
  --dsw-radius-xs: 4px;
  --dsw-radius-sm: 8px;
  --dsw-radius-md: 12px;
  --dsw-radius-lg: 16px;
  --dsw-radius-xl: 20px;
  --dsw-radius-panel: 28px;

  /* Elevation Shadows */
  --dsw-elevation-soft: 0 0 0 1px var(--mg-surface-seam), 0 2px 8px rgba(0, 0, 0, 0.28);
  --dsw-elevation-panel: 0 0 0 1px var(--mg-surface-seam), 0 8px 28px rgba(0, 0, 0, 0.42);
  --dsw-elevation-prominent: 0 0 0 1px var(--mg-border-interactive), 0 18px 44px rgba(0, 0, 0, 0.56);

  /* Motion & Focus */
  --ds-ease-in-out: cubic-bezier(0.4, 0, 0.2, 1);
  --dsw-focus-ring-width: 2px;

  /* Brand Typography */
  --dsh-font-family-text-default: "Söhne", "Switzer", "Adwaita Sans", "Nimbus Sans", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
  --dsh-font-family-code-default: "Berkeley Mono", "iA Writer Mono S", "Adwaita Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --mth-font-size-text: 14px;
  --mth-font-size-code: 12px;
  --mth-font-size-terminal: 13px;

  /* Backward-compatible --mth-* aliases */
  --mth-bg: var(--mg-surface-canvas);
  --mth-surface: var(--mg-surface-elevated);
  --mth-card: var(--mg-surface-elevated);
  --mth-card-hover: var(--mg-surface-recessed);
  --mth-border: var(--mg-surface-seam);
  --mth-primary: var(--mg-accent-primary);
  --mth-primary-hover: var(--mg-accent-hover);
  --mth-accent: var(--mg-accent-solar);
  --mth-amber: var(--mg-status-warn-fg);
  --mth-emerald: var(--mg-status-pass-fg);
  --mth-rose: var(--mg-status-danger-fg);
  --mth-text-main: var(--mg-ink-primary);
  --mth-text-muted: var(--mg-ink-secondary);
  --mth-font-mono: var(--dsh-font-family-code-default);
  --mth-font-sans: var(--dsh-font-family-text-default);
}

/* Explicit Light Theme Override (Warm Alabaster Paper) */
body.body--light,
body[data-ds-dark-theme="false"],
body[data-theme="light"] {
  --mg-surface-canvas: #F7F4EE;
  --mg-surface-elevated: #EFECE4;
  --mg-surface-recessed: #E7E3D9;
  --mg-surface-seam: #DDD8CC;
  --mg-border-interactive: #807A70;
  --mg-ink-primary: #131215;
  --mg-ink-secondary: #5B5650;
  --mg-ink-muted: #645E57;
  --mg-accent-primary: #B83718;
  --mg-accent-hover: #9C2D12;
  --mg-accent-active: #80230D;
  --mg-ink-on-accent: #F7F4EE;
  --mg-accent-solar: #F0A824;
  --mg-accent-solar-text: #966206;
  --mg-status-pass-fg: #1E6C5F;
  --mg-status-warn-fg: #8C5A08;
  --mg-status-danger-fg: #A62626;
  --mg-spark-ember: #B83718;
  --mg-spark-solar: #F0A824;
  --mg-spark-eye: #131215;
  --q-primary: #B83718 !important;

  --dsw-alias-bg-layer-3: #DFDBD0;
  --dsw-menu-surface-fill: rgba(239, 236, 228, 0.98);
  --dsw-alias-bg-mask-1: rgba(19, 18, 21, 0.24);
  --dsw-alias-border-l1: rgba(19, 18, 21, 0.05);
  --dsw-alias-file-diff-added-bg: rgba(30, 108, 95, 0.12);
  --dsw-alias-file-diff-deleted-bg: rgba(166, 38, 38, 0.12);

  --dsw-elevation-soft: 0 0 0 1px var(--mg-surface-seam), 0 2px 8px rgba(19, 18, 21, 0.06);
  --dsw-elevation-panel: 0 0 0 1px var(--mg-surface-seam), 0 8px 24px rgba(19, 18, 21, 0.10);
  --dsw-elevation-prominent: 0 0 0 1px var(--mg-border-interactive), 0 16px 40px rgba(19, 18, 21, 0.16);
}

html, body {
  --q-primary: var(--mg-accent-primary) !important;
  background-color: var(--mg-surface-canvas) !important;
  color: var(--mg-ink-primary) !important;
  font-family: var(--dsh-font-family-text-default) !important;
  font-size: var(--mth-font-size-text);
  overflow: hidden;
  margin: 0;
  padding: 0;
}

.mth-font-mono {
  font-family: var(--dsh-font-family-code-default) !important;
  font-size: var(--mth-font-size-code);
  font-variant-numeric: tabular-nums;
}

.mth-terminal-font {
  font-family: var(--dsh-font-family-code-default) !important;
  font-size: var(--mth-font-size-terminal);
  font-variant-numeric: tabular-nums;
}

/* Semantic surface classes (work identically in Light & Dark) */
.mth-canvas,
.mth-surface-base {
  background-color: var(--mg-surface-canvas) !important;
  color: var(--mg-ink-primary) !important;
}

.mth-sidebar,
.mth-surface-sidebar {
  background-color: var(--mg-surface-elevated) !important;
  color: var(--mg-ink-primary) !important;
  border-color: var(--mg-surface-seam) !important;
}

.mth-elevated,
.mth-surface-card {
  background-color: var(--mg-surface-elevated) !important;
  color: var(--mg-ink-primary) !important;
  border: 1px solid var(--mg-surface-seam);
  border-radius: var(--dsw-radius-lg);
}

.mth-recessed {
  background-color: var(--mg-surface-recessed) !important;
  color: var(--mg-ink-primary) !important;
  border: 1px solid var(--mg-surface-seam);
}

.mth-bubble-user {
  background-color: var(--mg-surface-recessed) !important;
  color: var(--mg-ink-primary) !important;
  border: 1px solid var(--mg-surface-seam);
  border-radius: var(--dsw-radius-lg);
}

.mth-composer-box,
.mth-surface-composer {
  background-color: var(--mg-surface-elevated) !important;
  color: var(--mg-ink-primary) !important;
  border: 1px solid var(--mg-surface-seam);
  border-radius: var(--dsw-radius-panel);
  box-shadow: var(--dsw-elevation-panel);
}

.mth-btn-neutral {
  background-color: var(--mg-surface-recessed) !important;
  color: var(--mg-ink-primary) !important;
  border: 1px solid var(--mg-surface-seam) !important;
  border-radius: var(--dsw-radius-md);
  transition: background-color 140ms var(--ds-ease-in-out), border-color 140ms var(--ds-ease-in-out);
}
.mth-btn-neutral:hover {
  background-color: var(--mg-surface-seam) !important;
  border-color: var(--mg-border-interactive) !important;
}

.mth-btn-accent,
.q-btn.mth-btn-accent,
.q-btn.bg-primary.mth-btn-accent {
  background-color: var(--mg-accent-primary) !important;
  color: var(--mg-ink-on-accent) !important;
  border: 1px solid transparent !important;
  border-radius: var(--dsw-radius-md);
  font-weight: 600;
}
.mth-btn-accent *,
.mth-btn-accent .q-icon,
.mth-btn-accent span,
.q-btn.mth-btn-accent *,
.q-btn.mth-btn-accent .q-icon,
.q-btn.mth-btn-accent span {
  color: var(--mg-ink-on-accent) !important;
}
.mth-btn-accent:hover,
.q-btn.mth-btn-accent:hover {
  background-color: var(--mg-accent-hover) !important;
}

.mth-btn-spread .q-btn__content {
  width: 100% !important;
  justify-content: space-between !important;
}

body .q-btn.mth-btn-neutral,
body .q-btn.text-primary.mth-btn-neutral {
  --q-primary: var(--mg-ink-primary) !important;
  background-color: var(--mg-surface-recessed) !important;
  color: var(--mg-ink-primary) !important;
}

body .q-btn.text-primary.mth-ink-primary,
body .q-btn.mth-ink-primary { --q-primary: var(--mg-ink-primary) !important; color: var(--mg-ink-primary) !important; }
body .q-btn.text-primary.mth-ink-secondary,
body .q-btn.mth-ink-secondary { --q-primary: var(--mg-ink-secondary) !important; color: var(--mg-ink-secondary) !important; }
body .q-btn.text-primary.mth-ink-muted,
body .q-btn.mth-ink-muted { --q-primary: var(--mg-ink-muted) !important; color: var(--mg-ink-muted) !important; }
body .q-btn.text-primary.mth-ink-accent,
body .q-btn.mth-ink-accent { --q-primary: var(--mg-accent-primary) !important; color: var(--mg-accent-primary) !important; }
body .q-btn.text-primary.mth-ink-warn,
body .q-btn.mth-ink-warn { --q-primary: var(--mg-status-warn-fg) !important; color: var(--mg-status-warn-fg) !important; }
body .q-btn.text-primary.mth-ink-danger,
body .q-btn.mth-ink-danger { --q-primary: var(--mg-status-danger-fg) !important; color: var(--mg-status-danger-fg) !important; }
body .q-btn.text-primary.mth-tab-active,
body .q-btn.mth-tab-active { --q-primary: var(--mg-ink-primary) !important; color: var(--mg-ink-primary) !important; }
body .q-btn.text-primary.mth-tab-idle,
body .q-btn.mth-tab-idle { --q-primary: var(--mg-ink-secondary) !important; color: var(--mg-ink-secondary) !important; }

.mth-row-hover {
  transition: background-color 120ms var(--ds-ease-in-out);
}
.mth-row-hover:hover {
  background-color: var(--mg-surface-recessed) !important;
}

.mth-row-selected {
  background-color: var(--mg-surface-recessed) !important;
  border-color: var(--mg-border-interactive) !important;
}

.mth-ink-primary { color: var(--mg-ink-primary) !important; }
.mth-ink-secondary { color: var(--mg-ink-secondary) !important; }
.mth-ink-muted { color: var(--mg-ink-muted) !important; }
.mth-ink-accent { color: var(--mg-accent-primary) !important; }
.mth-ink-solar { color: var(--mg-accent-solar-text) !important; }
.mth-ink-pass { color: var(--mg-status-pass-fg) !important; }
.mth-ink-warn { color: var(--mg-status-warn-fg) !important; }
.mth-ink-danger { color: var(--mg-status-danger-fg) !important; }
.mth-badge-pass { background-color: var(--mg-surface-recessed) !important; color: var(--mg-status-pass-fg) !important; border: 1px solid var(--mg-surface-seam); }
.mth-badge-warn { background-color: var(--mg-surface-recessed) !important; color: var(--mg-status-warn-fg) !important; border: 1px solid var(--mg-surface-seam); }
.mth-badge-danger { background-color: var(--mg-surface-recessed) !important; color: var(--mg-status-danger-fg) !important; border: 1px solid var(--mg-surface-seam); }
.mth-badge-accent { background-color: var(--mg-surface-recessed) !important; color: var(--mg-accent-primary) !important; border: 1px solid var(--mg-surface-seam); }
.mth-badge-neutral { background-color: var(--mg-surface-recessed) !important; color: var(--mg-ink-secondary) !important; border: 1px solid var(--mg-surface-seam); }
.mth-border-seam { border-color: var(--mg-surface-seam) !important; }
.mth-border-interactive { border-color: var(--mg-border-interactive) !important; }

.mth-tab-active {
  color: var(--mg-ink-primary) !important;
  border-bottom: 2px solid var(--mg-accent-primary) !important;
  font-weight: 600;
}
.mth-tab-idle {
  color: var(--mg-ink-secondary) !important;
  border-bottom: 2px solid transparent !important;
}
.mth-tab-idle:hover {
  color: var(--mg-ink-primary) !important;
}

.mth-menu-surface,
.q-menu {
  background-color: var(--mg-surface-elevated) !important;
  color: var(--mg-ink-primary) !important;
  border: 1px solid var(--mg-surface-seam) !important;
  border-radius: var(--dsw-radius-lg) !important;
  box-shadow: var(--dsw-elevation-panel) !important;
}

.q-dialog .q-card {
  background-color: var(--mg-surface-elevated) !important;
  color: var(--mg-ink-primary) !important;
  border: 1px solid var(--mg-surface-seam) !important;
  border-radius: var(--dsw-radius-xl);
}
.q-field__native,
.q-field__input,
.q-textarea .q-field__native {
  color: var(--mg-ink-primary) !important;
}
.q-field__native::placeholder {
  color: var(--mg-ink-muted) !important;
  opacity: 1 !important;
}

/* Markdown parity (GFM tables, code blocks, links) */
.mth-markdown {
  color: var(--mg-ink-primary);
  line-height: 1.65;
  overflow-wrap: anywhere;
}
.mth-markdown p { margin: 0 0 0.65em 0; }
.mth-markdown p:last-child { margin-bottom: 0; }
.mth-markdown a { color: var(--mg-accent-primary); text-decoration: underline; }
.mth-markdown code {
  font-family: var(--dsh-font-family-code-default);
  background: var(--mg-surface-recessed);
  border: 1px solid var(--mg-surface-seam);
  padding: 1px 5px;
  border-radius: var(--dsw-radius-xs);
  font-size: 0.9em;
}
.mth-markdown pre {
  background: var(--mg-surface-recessed);
  border: 1px solid var(--mg-surface-seam);
  border-radius: var(--dsw-radius-md);
  padding: 12px 14px;
  overflow-x: auto;
}
.mth-markdown pre code {
  background: transparent;
  border: none;
  padding: 0;
}
.mth-markdown table {
  border-collapse: collapse;
  width: 100%;
  margin: 0.75em 0;
  font-size: 13px;
}
.mth-markdown th,
.mth-markdown td {
  border: 1px solid var(--mg-surface-seam);
  padding: 6px 10px;
  text-align: left;
}
.mth-markdown th {
  background: var(--mg-surface-recessed);
  font-weight: 600;
}

/* Custom 5px Thin Scrollbars */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--mg-surface-seam); border-radius: 999px; }
::-webkit-scrollbar-thumb:hover { background: var(--mg-border-interactive); }

/* Keyboard Focus Ring */
:focus-visible {
  outline: var(--dsw-focus-ring-width) solid var(--mg-accent-primary);
  outline-offset: 2px;
}

/* Quasar resets */
.q-btn { text-transform: none !important; letter-spacing: normal !important; }
.q-focus-helper { display: none !important; }

/* Light-mode safety fallback for any legacy dark utility classes */
body[data-ds-dark-theme="false"] .text-white,
body[data-ds-dark-theme="false"] .text-slate-100,
body[data-ds-dark-theme="false"] .text-slate-200 {
  color: var(--mg-ink-primary) !important;
}
body[data-ds-dark-theme="false"] .text-slate-300,
body[data-ds-dark-theme="false"] .text-slate-400 {
  color: var(--mg-ink-secondary) !important;
}
body[data-ds-dark-theme="false"] .text-slate-500 {
  color: var(--mg-ink-muted) !important;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
"""


def apply_theme_mode(mode: str = "dark") -> None:
    """Apply 'dark', 'light', or 'system' theme mode to the active page."""
    normalized = mode if mode in ("dark", "light", "system") else "dark"
    try:
        if getattr(core, "loop", None) is not None:
            if normalized == "system":
                ui.run_javascript(
                    "const isDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;"
                    "if (window.Quasar && window.Quasar.Dark) window.Quasar.Dark.set(isDark);"
                    "document.body && document.body.setAttribute('data-ds-dark-theme', isDark ? 'true' : 'false');"
                    "document.body && document.body.classList.toggle('body--dark', isDark);"
                    "document.body && document.body.classList.toggle('body--light', !isDark);"
                )
            else:
                is_dark = "true" if normalized == "dark" else "false"
                ui.run_javascript(
                    f"if (window.Quasar && window.Quasar.Dark) window.Quasar.Dark.set({is_dark});"
                    f"document.body && document.body.setAttribute('data-ds-dark-theme', '{is_dark}');"
                    f"document.body && document.body.classList.toggle('body--dark', {is_dark});"
                    f"document.body && document.body.classList.toggle('body--light', !{is_dark});"
                )
    except Exception:
        pass


def apply_font_sizes(
    text_px: int = 14,
    code_px: int = 12,
    terminal_px: int = 13,
) -> None:
    """Update dynamic font size CSS custom properties on the document root."""
    t_px = max(10, min(22, int(text_px)))
    c_px = max(10, min(16, int(code_px)))
    term_px = max(10, min(20, int(terminal_px)))
    try:
        if getattr(core, "loop", None) is not None:
            ui.run_javascript(
                "const r = document.documentElement;"
                f"r.style.setProperty('--mth-font-size-text', '{t_px}px');"
                f"r.style.setProperty('--mth-font-size-code', '{c_px}px');"
                f"r.style.setProperty('--mth-font-size-terminal', '{term_px}px');"
            )
    except Exception:
        pass


def setup_mth_theme(mode: str = "dark") -> None:
    """Inject Magitech (01 · Spark) + DSH-parity CSS, favicon, and active theme mode."""
    apply_theme_mode(mode)
    ui.add_head_html(
        f'<link rel="icon" type="image/svg+xml" href="{favicon_data_url()}" />'
        f"<style>{MTH_THEME_CSS}</style>"
    )
