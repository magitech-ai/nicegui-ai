"""MTH visual styling tokens, DSH-parity CSS variables, light/dark modes, and typography."""

from __future__ import annotations

from nicegui import core, ui

MTH_THEME_CSS = """
:root {
  /* DSH Light Theme Design Platform Tokens */
  --dsw-alias-bg-base: #ffffff;
  --dsw-alias-bg-layer-1: #ffffff;
  --dsw-alias-bg-layer-2: #f8fafc;
  --dsw-alias-bg-layer-3: #f1f5f9;
  --dsw-specific-sidebar-fill: rgb(249, 250, 251);
  --dsw-specific-input-major: #ffffff;
  --dsw-specific-bubble: rgb(237, 243, 254);
  --dsw-alias-card-fill: rgb(250, 250, 250);
  --dsw-alias-card-hover: rgb(245, 245, 245);
  --dsw-alias-markdown-code-block: rgb(249, 250, 251);
  --dsw-menu-surface-fill: rgba(252, 253, 254, 0.78);
  --dsw-menu-backdrop-filter: blur(40px) saturate(150%);
  --dsw-alias-bg-mask-1: rgba(0, 0, 0, 0.24);

  --dsw-alias-label-primary: rgb(15, 17, 21);
  --dsw-alias-label-secondary: rgb(97, 102, 107);
  --dsw-alias-label-tertiary: rgb(129, 133, 140);
  --dsw-alias-label-caption: rgb(173, 178, 184);

  --dsw-alias-border-l1: rgba(0, 0, 0, 0.04);
  --dsw-alias-border-l2: rgba(0, 0, 0, 0.08);
  --dsw-alias-border-l3: rgba(0, 0, 0, 0.12);
  --dsw-alias-border-l4: rgba(0, 0, 0, 0.16);

  --dsw-alias-state-business-primary: #4176e6;
  --dsw-alias-link: #4176e6;
  --dsw-alias-state-success: rgb(34, 197, 94);
  --dsw-alias-state-warn: rgb(245, 158, 11);
  --dsw-alias-state-error: rgb(236, 19, 19);
  --dsw-alias-state-done: rgb(124, 58, 237);

  --dsw-alias-file-diff-added-bg: rgba(34, 197, 94, 0.12);
  --dsw-alias-file-diff-deleted-bg: rgba(239, 68, 68, 0.12);

  /* Unified DSH Radius Scale */
  --dsw-radius-xs: 4px;
  --dsw-radius-sm: 8px;
  --dsw-radius-md: 12px;
  --dsw-radius-lg: 16px;
  --dsw-radius-xl: 20px;
  --dsw-radius-panel: 28px;

  /* Elevation Shadows */
  --dsw-elevation-soft: 0 0 0 0.5px var(--dsw-alias-border-l2), 0 2px 8px rgba(0, 0, 0, 0.06);
  --dsw-elevation-panel: 0 0 0 0.5px var(--dsw-alias-border-l3), 0 8px 24px rgba(0, 0, 0, 0.08);
  --dsw-elevation-prominent: 0 0 0 0.5px var(--dsw-alias-border-l3), 0 16px 40px rgba(0, 0, 0, 0.14);

  /* Motion & Focus */
  --ds-ease-in-out: cubic-bezier(0.4, 0, 0.2, 1);
  --dsw-focus-ring-width: 2px;

  /* Typography */
  --dsh-font-family-text-default: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", Helvetica, Arial, sans-serif;
  --dsh-font-family-code-default: "SF Mono", "JetBrains Mono", "Fira Code", Consolas, "Liberation Mono", Menlo, Courier, "PingFang SC", "Microsoft YaHei";
  --mth-font-size-text: 14px;
  --mth-font-size-code: 12px;
  --mth-font-size-terminal: 13px;

  /* Legacy --mth-* aliases mapped to DSH tokens */
  --mth-bg: var(--dsw-alias-bg-base);
  --mth-surface: var(--dsw-specific-sidebar-fill);
  --mth-card: var(--dsw-alias-card-fill);
  --mth-card-hover: var(--dsw-alias-card-hover);
  --mth-border: var(--dsw-alias-border-l3);
  --mth-primary: var(--dsw-alias-state-business-primary);
  --mth-primary-hover: #2563eb;
  --mth-accent: var(--dsw-alias-state-done);
  --mth-amber: var(--dsw-alias-state-warn);
  --mth-emerald: var(--dsw-alias-state-success);
  --mth-rose: var(--dsw-alias-state-error);
  --mth-text-main: var(--dsw-alias-label-primary);
  --mth-text-muted: var(--dsw-alias-label-secondary);
  --mth-font-mono: var(--dsh-font-family-code-default);
  --mth-font-sans: var(--dsh-font-family-text-default);
}

body.body--dark,
body[data-ds-dark-theme="true"] {
  --dsw-alias-bg-base: rgb(21, 21, 23);
  --dsw-alias-bg-layer-1: rgb(35, 35, 36);
  --dsw-alias-bg-layer-2: rgb(44, 44, 46);
  --dsw-alias-bg-layer-3: rgb(53, 54, 56);
  --dsw-specific-sidebar-fill: rgb(27, 27, 28);
  --dsw-specific-input-major: rgb(44, 44, 46);
  --dsw-specific-bubble: rgb(44, 44, 46);
  --dsw-alias-card-fill: rgb(33, 33, 35);
  --dsw-alias-card-hover: rgb(41, 41, 43);
  --dsw-alias-markdown-code-block: rgb(27, 27, 28);
  --dsw-menu-surface-fill: rgba(48, 49, 54, 0.72);
  --dsw-alias-bg-mask-1: rgba(0, 0, 0, 0.50);

  --dsw-alias-label-primary: rgb(249, 250, 251);
  --dsw-alias-label-secondary: rgb(207, 211, 214);
  --dsw-alias-label-tertiary: rgb(173, 178, 184);
  --dsw-alias-label-caption: rgb(129, 133, 140);

  --dsw-alias-border-l1: rgba(255, 255, 255, 0.06);
  --dsw-alias-border-l2: rgba(255, 255, 255, 0.10);
  --dsw-alias-border-l3: rgba(255, 255, 255, 0.14);
  --dsw-alias-border-l4: rgba(255, 255, 255, 0.20);

  --dsw-alias-state-business-primary: #7aaaff;
  --dsw-alias-link: #7aaaff;
  --dsw-alias-state-error: rgb(242, 90, 90);
  --dsw-alias-state-done: rgb(167, 139, 250);

  --dsw-alias-file-diff-added-bg: rgba(34, 197, 94, 0.16);
  --dsw-alias-file-diff-deleted-bg: rgba(242, 90, 90, 0.16);

  --dsw-elevation-soft: 0 0 0 0.5px var(--dsw-alias-border-l2), 0 2px 8px rgba(0, 0, 0, 0.28);
  --dsw-elevation-panel: 0 0 0 0.5px var(--dsw-alias-border-l3), 0 8px 28px rgba(0, 0, 0, 0.42);
  --dsw-elevation-prominent: 0 0 0 0.5px var(--dsw-alias-border-l4), 0 18px 44px rgba(0, 0, 0, 0.56);
}

body {
  background-color: var(--dsw-alias-bg-base) !important;
  color: var(--dsw-alias-label-primary) !important;
  font-family: var(--dsh-font-family-text-default) !important;
  font-size: var(--mth-font-size-text);
  overflow: hidden;
  margin: 0;
  padding: 0;
}

.mth-font-mono {
  font-family: var(--dsh-font-family-code-default) !important;
  font-size: var(--mth-font-size-code);
}

.mth-terminal-font {
  font-family: var(--dsh-font-family-code-default) !important;
  font-size: var(--mth-font-size-terminal);
}

.mth-surface-base {
  background-color: var(--dsw-alias-bg-base);
  color: var(--dsw-alias-label-primary);
}

.mth-surface-sidebar {
  background-color: var(--dsw-specific-sidebar-fill);
  border-color: var(--dsw-alias-border-l2);
}

.mth-surface-card {
  background-color: var(--dsw-alias-card-fill);
  border: 0.5px solid var(--dsw-alias-border-l2);
  border-radius: var(--dsw-radius-lg);
}

.mth-surface-composer {
  background-color: var(--dsw-specific-input-major);
  border-radius: var(--dsw-radius-panel);
  box-shadow: var(--dsw-elevation-panel);
}

.mth-menu-surface {
  background-color: var(--dsw-menu-surface-fill) !important;
  backdrop-filter: var(--dsw-menu-backdrop-filter);
  -webkit-backdrop-filter: var(--dsw-menu-backdrop-filter);
  border: 0.5px solid var(--dsw-alias-border-l3);
  border-radius: var(--dsw-radius-lg);
}

/* Custom 5px Thin Scrollbars */
::-webkit-scrollbar {
  width: 5px;
  height: 5px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: var(--dsw-alias-border-l3);
  border-radius: 999px;
}
::-webkit-scrollbar-thumb:hover {
  background: var(--dsw-alias-label-tertiary);
}

/* Keyboard Focus Ring */
:focus-visible {
  outline: var(--dsw-focus-ring-width) solid var(--dsw-alias-state-business-primary);
  outline-offset: 1px;
}

/* Quasar resets */
.q-btn {
  text-transform: none !important;
  letter-spacing: normal !important;
}
.q-focus-helper {
  display: none !important;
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
    dark = ui.dark_mode()
    if normalized == "light":
        dark.disable()
    elif normalized == "system":
        dark.auto()
    else:
        dark.enable()
    try:
        if getattr(core, "loop", None) is not None:
            is_dark = "true" if normalized == "dark" else "false"
            ui.run_javascript(
                f"document.body && document.body.setAttribute('data-ds-dark-theme', '{is_dark}');"
            )
    except Exception:
        pass


def apply_font_sizes(
    text_px: int = 14,
    code_px: int = 12,
    terminal_px: int = 13,
) -> None:
    """Update dynamic DSH-parity font size CSS custom properties on the document root."""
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
    """Inject MTH DSH-parity theme styles and configure theme mode."""
    apply_theme_mode(mode)
    ui.add_head_html(f"<style>{MTH_THEME_CSS}</style>")
