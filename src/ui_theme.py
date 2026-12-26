"""
src/ui_theme.py
Centralized Vercel-inspired design system (DESIGN.md) for HireMatch AI.

Includes:
- Complete Light, Dark, and System theme tokens with WCAG AA contrast.
- Deterministic theme synchronization across CSS variables (:root[data-hm-theme]),
  st.session_state, st.query_params, localStorage, and Streamlit 1.67.0's native
  Emotion ThemeContext (Custom Theme Light / Dark / Auto).
- Exact Streamlit 1.67.0 React Aria + Emotion data-testid widget selectors so
  every input, textarea, selectbox, multiselect, dropdown, tab, popover, json
  viewer, dataframe, alert, expander, and radio matches the active theme.
- Self-contained, deterministically replayable Dark Mode Wipe transition (#1)
  and leak-free progressive enhancement script (cleanup stored on
  window.parent.__hmCleanups).
- Full reduced-motion support, zero external dependencies, zero CDNs, and
  html.escape() on every user-supplied string.
"""

from __future__ import annotations

from html import escape
import json
import re
from typing import Any, Iterable

import streamlit as st

from src.demo_security import is_demo_mode

# ---------------------------------------------------------------------------
# Dual Theme Token Sets (DESIGN.md light + purpose-built dark equivalents)
# ---------------------------------------------------------------------------
LIGHT_TOKENS: dict[str, str] = {
    "primary": "#171717",
    "on_primary": "#ffffff",
    "ink": "#171717",
    "body": "#4d4d4d",
    "caption": "#666666",       # 5.74:1 AA on #ffffff, 5.27:1 on #f5f5f5
    "mute": "#888888",          # placeholders and decorative elements
    "hairline": "#ebebeb",
    "hairline_strong": "#a1a1a1",
    "canvas": "#ffffff",
    "canvas_soft": "#fafafa",
    "canvas_soft_2": "#f5f5f5",
    "header_bg": "rgba(250, 250, 250, 0.94)",
    "link": "#0070f3",          # 4.55:1 AA on #ffffff
    "link_deep": "#0761d1",     # 5.77:1 AA on #ffffff, 4.51:1 on #d3e5ff
    "link_bg_soft": "#d3e5ff",
    "success": "#0070f3",
    "error": "#ee0000",
    "error_soft": "#f7d4d6",
    "error_deep": "#c50000",    # 4.55:1 AA on #f7d4d6
    "warning": "#f5a623",
    "warning_soft": "#ffefcf",
    "warning_deep": "#ab570a",  # 4.51:1 AA on #ffefcf
    "violet": "#7928ca",
    "violet_soft": "#d8ccf1",
    "violet_deep": "#4c2889",   # 7.01:1 AAA on #d8ccf1
    "cyan": "#50e3c2",
    "cyan_soft": "#aaffec",
    "cyan_deep": "#29bc9b",
    "cyan_ink": "#0f5c4b",      # 6.87:1 AA on #aaffec
    "highlight_pink": "#ff0080",
    "highlight_magenta": "#eb367f",
    "featured_bg": "#171717",
    "featured_fg": "#ffffff",
    "featured_label": "#a1a1a1",
    "featured_caption": "#ebebeb",
    "selection_bg": "#171717",
    "selection_fg": "#f2f2f2",
    "shadow_1": "0 0 0 1px rgba(0, 0, 0, 0.08)",
    "shadow_2": "0 0 0 1px rgba(0, 0, 0, 0.08), 0px 1px 1px rgba(0, 0, 0, 0.02), 0px 2px 2px rgba(0, 0, 0, 0.04)",
    "shadow_3": "0 0 0 1px rgba(0, 0, 0, 0.14), 0px 2px 2px rgba(0, 0, 0, 0.04), 0px 8px 8px -8px rgba(0, 0, 0, 0.04)",
    "shadow_5": "0 0 0 1px rgba(0, 0, 0, 0.08), 0px 1px 1px rgba(0, 0, 0, 0.02), 0px 8px 16px -4px rgba(0, 0, 0, 0.04), 0px 24px 32px -8px rgba(0, 0, 0, 0.06)",
    "hover_primary": "#2e2e2e",
    "hero_grad_1": "rgba(0, 124, 240, 0.11)",
    "hero_grad_2": "rgba(0, 223, 216, 0.10)",
    "hero_grad_3": "rgba(121, 40, 202, 0.08)",
    "hero_grad_4": "rgba(255, 0, 128, 0.06)",
    "hero_grad_5": "rgba(249, 203, 40, 0.07)",
    "focus_ring": "rgba(0, 112, 243, 0.16)",
    "tab_active_shadow": "0 0 0 1px rgba(0, 0, 0, 0.08), 0 1px 2px rgba(0, 0, 0, 0.04)",
    "skeleton_base": "#efefef",
    "skeleton_shine": "#f9f9f9",
    "avatar_bg": "#171717",
    "avatar_fg": "#ffffff",
    "avatar_ring": "#ffffff",
    "notice_border": "rgba(171, 87, 10, 0.24)",
    "chip_match_border": "rgba(41, 188, 155, 0.30)",
    "chip_miss_border": "rgba(197, 0, 0, 0.20)",
    "chip_pref_border": "rgba(76, 40, 137, 0.22)",
    "chart_top": "#0070f3",
    "chart_ink": "#171717",
    "chart_violet": "#7928ca",
    "chart_match": "#29bc9b",
    "chart_warn": "#f5a623",
    "chart_err": "#ee0000",
    "scheme": "light",
}

DARK_TOKENS: dict[str, str] = {
    "primary": "#ededed",
    "on_primary": "#0a0a0a",
    "ink": "#ededed",           # 16.5:1 AAA on #111111
    "body": "#a1a1a1",          # 7.4:1 AAA on #111111
    "caption": "#949494",       # 6.2:1 AA on #111111, 5.6:1 on #1a1a1a
    "mute": "#737373",          # placeholders and decorative elements
    "hairline": "#262626",
    "hairline_strong": "#454545",
    "canvas": "#111111",
    "canvas_soft": "#0a0a0a",
    "canvas_soft_2": "#1a1a1a",
    "header_bg": "rgba(10, 10, 10, 0.94)",
    "link": "#3291ff",          # 5.8:1 AA on #111111
    "link_deep": "#79b8ff",     # 7.4:1 AAA on #102542, 9.0:1 on #111111
    "link_bg_soft": "#102542",
    "success": "#3291ff",
    "error": "#ff4d4d",
    "error_soft": "#331012",
    "error_deep": "#ff8080",    # 6.5:1 AA on #331012
    "warning": "#f5a623",
    "warning_soft": "#2e2009",
    "warning_deep": "#fbbf24",  # 9.2:1 AAA on #2e2009
    "violet": "#a855f7",
    "violet_soft": "#231438",
    "violet_deep": "#c4b5fd",   # 9.1:1 AAA on #231438
    "cyan": "#50e3c2",
    "cyan_soft": "#0c2b24",
    "cyan_deep": "#29bc9b",
    "cyan_ink": "#50e3c2",      # 9.8:1 AAA on #0c2b24
    "highlight_pink": "#ff0080",
    "highlight_magenta": "#eb367f",
    "featured_bg": "#ededed",   # polarity-flipped dark featured card
    "featured_fg": "#0a0a0a",
    "featured_label": "#4d4d4d",
    "featured_caption": "#333333",
    "selection_bg": "#ededed",
    "selection_fg": "#0a0a0a",
    "shadow_1": "0 0 0 1px rgba(255, 255, 255, 0.10)",
    "shadow_2": "0 0 0 1px rgba(255, 255, 255, 0.10), 0px 1px 1px rgba(0, 0, 0, 0.35), 0px 2px 4px rgba(0, 0, 0, 0.30)",
    "shadow_3": "0 0 0 1px rgba(255, 255, 255, 0.18), 0px 2px 4px rgba(0, 0, 0, 0.40), 0px 8px 16px -8px rgba(0, 0, 0, 0.50)",
    "shadow_5": "0 0 0 1px rgba(255, 255, 255, 0.12), 0px 2px 4px rgba(0, 0, 0, 0.45), 0px 12px 24px -4px rgba(0, 0, 0, 0.55), 0px 24px 36px -8px rgba(0, 0, 0, 0.60)",
    "hover_primary": "#d4d4d4",
    "hero_grad_1": "rgba(0, 124, 240, 0.18)",
    "hero_grad_2": "rgba(0, 223, 216, 0.12)",
    "hero_grad_3": "rgba(121, 40, 202, 0.16)",
    "hero_grad_4": "rgba(255, 0, 128, 0.12)",
    "hero_grad_5": "rgba(249, 203, 40, 0.08)",
    "focus_ring": "rgba(50, 145, 255, 0.28)",
    "tab_active_shadow": "0 0 0 1px rgba(255, 255, 255, 0.12), 0 1px 2px rgba(0, 0, 0, 0.35)",
    "skeleton_base": "#1b1b1b",
    "skeleton_shine": "#262626",
    "avatar_bg": "#262626",
    "avatar_fg": "#ededed",
    "avatar_ring": "#0a0a0a",
    "notice_border": "rgba(251, 191, 36, 0.26)",
    "chip_match_border": "rgba(80, 227, 194, 0.28)",
    "chip_miss_border": "rgba(255, 128, 128, 0.28)",
    "chip_pref_border": "rgba(196, 181, 253, 0.28)",
    "chart_top": "#3291ff",
    "chart_ink": "#ededed",
    "chart_violet": "#a855f7",
    "chart_match": "#29bc9b",
    "chart_warn": "#f5a623",
    "chart_err": "#ff4d4d",
    "scheme": "dark",
}

# Backwards-compatible light-default module constants
PRIMARY = INK = LIGHT_TOKENS["ink"]
ON_PRIMARY = CANVAS = LIGHT_TOKENS["canvas"]
CANVAS_SOFT = LIGHT_TOKENS["canvas_soft"]
CANVAS_SOFT_2 = LIGHT_TOKENS["canvas_soft_2"]
BODY = LIGHT_TOKENS["body"]
CAPTION = LIGHT_TOKENS["caption"]
MUTE = LIGHT_TOKENS["mute"]
HAIRLINE = LIGHT_TOKENS["hairline"]
HAIRLINE_STRONG = LIGHT_TOKENS["hairline_strong"]
LINK = SUCCESS = LIGHT_TOKENS["link"]
LINK_DEEP = LIGHT_TOKENS["link_deep"]
LINK_BG_SOFT = LIGHT_TOKENS["link_bg_soft"]
ERROR = LIGHT_TOKENS["error"]
ERROR_SOFT = LIGHT_TOKENS["error_soft"]
ERROR_DEEP = LIGHT_TOKENS["error_deep"]
WARNING = LIGHT_TOKENS["warning"]
WARNING_SOFT = LIGHT_TOKENS["warning_soft"]
WARNING_DEEP = LIGHT_TOKENS["warning_deep"]
VIOLET = LIGHT_TOKENS["violet"]
VIOLET_SOFT = LIGHT_TOKENS["violet_soft"]
VIOLET_DEEP = LIGHT_TOKENS["violet_deep"]
CYAN = LIGHT_TOKENS["cyan"]
CYAN_SOFT = LIGHT_TOKENS["cyan_soft"]
CYAN_DEEP = LIGHT_TOKENS["cyan_deep"]
CYAN_INK = LIGHT_TOKENS["cyan_ink"]

_VALID_THEMES = ("light", "dark", "system")

# ---------------------------------------------------------------------------
# Consistent Monochrome Inline SVG Icon Library (stroke-width 1.5)
# ---------------------------------------------------------------------------
_ICON_PATHS: dict[str, str] = {
    "sun": (
        '<circle cx="12" cy="12" r="4"/>'
        '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41'
        'M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>'
    ),
    "moon": '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    "monitor": (
        '<rect x="2" y="3" width="20" height="14" rx="2"/>'
        '<path d="M8 21h8M12 17v4"/>'
    ),
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "alert": (
        '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
        '<path d="M12 9v4M12 17h.01"/>'
    ),
    "info": (
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M12 16v-4M12 8h.01"/>'
    ),
    "x": '<path d="M18 6L6 18M6 6l12 12"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/>',
    "logo": '<path d="M12 3L22 20H2L12 3Z" fill="currentColor" stroke="none"/>',
}


def icon(name: str, size: int = 16, cls: str = "") -> str:
    """Return a clean monochrome inline SVG icon from the unified set."""
    body = _ICON_PATHS.get(name, _ICON_PATHS["info"])
    cls_attr = f' class="{escape(cls)}"' if cls else ""
    return (
        f'<svg{cls_attr} width="{int(size)}" height="{int(size)}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="1.5" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


# ---------------------------------------------------------------------------
# Theme State & Persistence Helpers
# ---------------------------------------------------------------------------
def get_theme_mode() -> str:
    """Return active theme mode preference: 'light', 'dark', or 'system'."""
    if "hm_theme" in st.session_state and st.session_state["hm_theme"] in _VALID_THEMES:
        mode = st.session_state["hm_theme"]
    else:
        qp = st.query_params.get("theme", "light")
        mode = qp if qp in _VALID_THEMES else "light"
        st.session_state["hm_theme"] = mode
    # Sync OS theme hint from query params whenever present
    os_qp = st.query_params.get("os_theme")
    if os_qp in ("light", "dark"):
        st.session_state["hm_os_theme"] = os_qp
    # Keep theme query param synced across multi-page navigation
    try:
        if st.query_params.get("theme") != mode:
            st.query_params["theme"] = mode
    except Exception:
        pass
    return mode


def get_resolved_theme() -> str:
    """Resolve 'system' to 'dark' or 'light' using os_theme hint when available."""
    mode = get_theme_mode()
    if mode in ("light", "dark"):
        return mode
    os_hint = st.session_state.get("hm_os_theme") or st.query_params.get("os_theme", "light")
    return "dark" if os_hint == "dark" else "light"


def get_theme_tokens() -> dict[str, str]:
    """Return the resolved token dictionary for Python-side consumers (e.g. Altair)."""
    return DARK_TOKENS if get_resolved_theme() == "dark" else LIGHT_TOKENS


def _set_theme_mode(new_mode: str) -> None:
    if new_mode not in _VALID_THEMES:
        return
    prev = st.session_state.get("hm_theme", "light")
    if new_mode == prev:
        return
    st.session_state["hm_prev_theme"] = prev
    st.session_state["hm_theme"] = new_mode
    st.session_state["hm_wipe_nonce"] = int(st.session_state.get("hm_wipe_nonce", 0)) + 1
    st.session_state["hm_wipe_pending"] = True
    try:
        st.query_params["theme"] = new_mode
    except Exception:
        pass


def _token_vars(tokens: dict[str, str]) -> str:
    """Format a token dictionary into CSS custom property declarations."""
    lines = [
        f"color-scheme: {tokens['scheme']};",
        f"--ds-primary: {tokens['primary']};",
        f"--ds-on-primary: {tokens['on_primary']};",
        f"--ds-ink: {tokens['ink']};",
        f"--ds-body: {tokens['body']};",
        f"--ds-caption: {tokens['caption']};",
        f"--ds-mute: {tokens['mute']};",
        f"--ds-hairline: {tokens['hairline']};",
        f"--ds-hairline-strong: {tokens['hairline_strong']};",
        f"--ds-canvas: {tokens['canvas']};",
        f"--ds-canvas-soft: {tokens['canvas_soft']};",
        f"--ds-canvas-soft-2: {tokens['canvas_soft_2']};",
        f"--ds-header-bg: {tokens['header_bg']};",
        f"--ds-link: {tokens['link']};",
        f"--ds-link-deep: {tokens['link_deep']};",
        f"--ds-link-bg-soft: {tokens['link_bg_soft']};",
        f"--ds-error: {tokens['error']};",
        f"--ds-error-soft: {tokens['error_soft']};",
        f"--ds-error-deep: {tokens['error_deep']};",
        f"--ds-warning: {tokens['warning']};",
        f"--ds-warning-soft: {tokens['warning_soft']};",
        f"--ds-warning-deep: {tokens['warning_deep']};",
        f"--ds-violet: {tokens['violet']};",
        f"--ds-violet-soft: {tokens['violet_soft']};",
        f"--ds-violet-deep: {tokens['violet_deep']};",
        f"--ds-cyan: {tokens['cyan']};",
        f"--ds-cyan-soft: {tokens['cyan_soft']};",
        f"--ds-cyan-deep: {tokens['cyan_deep']};",
        f"--ds-cyan-ink: {tokens['cyan_ink']};",
        f"--ds-featured-bg: {tokens['featured_bg']};",
        f"--ds-featured-fg: {tokens['featured_fg']};",
        f"--ds-featured-label: {tokens['featured_label']};",
        f"--ds-featured-caption: {tokens['featured_caption']};",
        f"--ds-selection-bg: {tokens['selection_bg']};",
        f"--ds-selection-fg: {tokens['selection_fg']};",
        f"--ds-shadow-1: {tokens['shadow_1']};",
        f"--ds-shadow-2: {tokens['shadow_2']};",
        f"--ds-shadow-3: {tokens['shadow_3']};",
        f"--ds-shadow-5: {tokens['shadow_5']};",
        f"--ds-hover-primary: {tokens['hover_primary']};",
        f"--ds-hero-g1: {tokens['hero_grad_1']};",
        f"--ds-hero-g2: {tokens['hero_grad_2']};",
        f"--ds-hero-g3: {tokens['hero_grad_3']};",
        f"--ds-hero-g4: {tokens['hero_grad_4']};",
        f"--ds-hero-g5: {tokens['hero_grad_5']};",
        f"--ds-focus-ring: {tokens['focus_ring']};",
        f"--ds-tab-active-shadow: {tokens['tab_active_shadow']};",
        f"--ds-skeleton-base: {tokens['skeleton_base']};",
        f"--ds-skeleton-shine: {tokens['skeleton_shine']};",
        f"--ds-avatar-bg: {tokens['avatar_bg']};",
        f"--ds-avatar-fg: {tokens['avatar_fg']};",
        f"--ds-avatar-ring: {tokens['avatar_ring']};",
        f"--ds-notice-border: {tokens['notice_border']};",
        f"--ds-chip-match-border: {tokens['chip_match_border']};",
        f"--ds-chip-miss-border: {tokens['chip_miss_border']};",
        f"--ds-chip-pref-border: {tokens['chip_pref_border']};",
    ]
    return "\n    ".join(lines)


def _build_css(mode: str) -> str:
    """Build complete stylesheet for light, dark, or OS-driven system mode."""
    resolved = get_resolved_theme() if mode == "system" else mode
    initial_tokens = DARK_TOKENS if resolved == "dark" else LIGHT_TOKENS
    system_override = (
        f"@media (prefers-color-scheme: dark) {{\n  :root:not([data-hm-theme=\"light\"]) {{\n    {_token_vars(DARK_TOKENS)}\n  }}\n}}"
        if mode == "system"
        else ""
    )

    return f"""
<style>
:root {{
    {_token_vars(initial_tokens)}

    /* Typography */
    --font-sans: Geist, Inter, system-ui, -apple-system, 'Segoe UI', sans-serif;
    --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;

    /* 4px Spacing Scale */
    --space-xxs: 4px;
    --space-xs: 8px;
    --space-sm: 12px;
    --space-md: 16px;
    --space-lg: 24px;
    --space-xl: 32px;
    --space-2xl: 40px;
    --space-3xl: 48px;
    --space-4xl: 64px;

    /* Radii */
    --radius-xs: 4px;
    --radius-sm: 6px;
    --radius-md: 8px;
    --radius-lg: 12px;
    --radius-xl: 16px;
    --radius-full: 9999px;

    /* Motion Tokens */
    --dur-fast: 120ms;
    --dur-base: 180ms;
    --dur-slow: 320ms;
    --dur-wipe: 460ms;
    --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
    --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
}}

:root[data-hm-theme="light"] {{
    {_token_vars(LIGHT_TOKENS)}
}}

:root[data-hm-theme="dark"] {{
    {_token_vars(DARK_TOKENS)}
}}

{system_override}

/* ---------- Selection & Base Canvas ---------- */
::selection {{
    background: var(--ds-selection-bg);
    color: var(--ds-selection-fg);
}}

html, body, [class*="css"], .stApp {{
    font-family: var(--font-sans);
    color: var(--ds-ink);
    background: var(--ds-canvas-soft) !important;
    -webkit-font-smoothing: antialiased;
}}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
.main {{
    background: var(--ds-canvas-soft) !important;
    color: var(--ds-ink) !important;
}}

[data-testid="stHeader"] {{
    background: var(--ds-header-bg) !important;
    border-bottom: 1px solid var(--ds-hairline);
}}

[data-testid="stToolbar"] button,
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapseButton"] button {{
    color: var(--ds-body) !important;
}}

/* Collapse zero-height enhancer script container so it adds zero vertical gap */
[data-testid="stElementContainer"]:has(.ds-enhancer-marker),
[data-testid="stHtml"]:has(.ds-enhancer-marker),
.element-container:has(.ds-enhancer-marker) {{
    position: absolute !important;
    width: 0 !important;
    height: 0 !important;
    overflow: hidden !important;
    margin: 0 !important;
    padding: 0 !important;
    pointer-events: none !important;
}}

.block-container {{
    max-width: 1280px;
    padding: 72px var(--space-lg) var(--space-4xl) var(--space-lg) !important;
}}

/* ---------- Typography Hierarchy (display ceiling: weight 600) ---------- */
h1, h2, h3, h4 {{
    font-family: var(--font-sans);
    color: var(--ds-ink) !important;
    font-weight: 600;
}}
h1 {{ font-size: 32px; line-height: 40px; letter-spacing: -1.28px; }}
h2 {{ font-size: 24px; line-height: 32px; letter-spacing: -0.96px; }}
h3 {{ font-size: 20px; line-height: 28px; letter-spacing: -0.6px; }}
h4 {{ font-size: 16px; line-height: 24px; letter-spacing: -0.28px; font-weight: 500; }}

p, li, .stMarkdown {{
    color: var(--ds-body);
    font-size: 14px;
    line-height: 20px;
}}
label, [data-testid="stWidgetLabel"] p {{
    color: var(--ds-ink) !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    letter-spacing: -0.28px;
}}
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
[data-testid="InputInstructions"] {{
    color: var(--ds-caption) !important;
    opacity: 1 !important;
    font-size: 12px !important;
    line-height: 16px !important;
}}
a {{
    color: var(--ds-link-deep) !important;
    text-decoration: none;
}}
a:hover {{ text-decoration: underline; }}
code {{
    font-family: var(--font-mono);
    font-size: 13px;
    line-height: 20px;
    background: var(--ds-canvas-soft-2) !important;
    color: var(--ds-ink) !important;
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-xs);
    padding: 1px 4px;
}}
hr {{
    border: none;
    height: 1px;
    background: var(--ds-hairline);
    margin: var(--space-lg) 0;
}}

/* ---------- Sidebar (ex-app-shell-row) ---------- */
[data-testid="stSidebar"] {{
    background: var(--ds-canvas-soft) !important;
    border-right: 1px solid var(--ds-hairline);
}}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{
    padding-top: var(--space-md);
}}
[data-testid="stSidebarNav"] {{
    padding-top: var(--space-xs);
}}
[data-testid="stSidebarNav"] ul {{
    gap: var(--space-xxs);
}}
[data-testid="stSidebarNav"] a {{
    border-radius: var(--radius-sm);
    margin: 2px var(--space-xs);
    padding: var(--space-xs) var(--space-sm);
    color: var(--ds-body) !important;
    font-size: 14px;
    line-height: 20px;
    font-weight: 400;
    letter-spacing: -0.28px;
    border-left: 2px solid transparent;
    transition: background var(--dur-fast) ease, color var(--dur-fast) ease;
}}
[data-testid="stSidebarNav"] a span {{
    color: inherit !important;
    font-weight: inherit !important;
}}
[data-testid="stSidebarNav"] a:hover {{
    background: var(--ds-canvas-soft-2);
    color: var(--ds-ink) !important;
}}
[data-testid="stSidebarNav"] a[aria-current="page"] {{
    background: var(--ds-canvas);
    color: var(--ds-ink) !important;
    font-weight: 500;
    border-left: 2px solid var(--ds-primary);
    box-shadow: var(--ds-shadow-1);
}}
[data-testid="stSidebarNav"] a:focus-visible {{
    outline: 2px solid var(--ds-link);
    outline-offset: 2px;
}}

/* Theme Segmented Toggle inside Sidebar (Toggle Squash + Crossfade Icons) */
.ds-theme-label {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: var(--space-xs) var(--space-sm) 4px var(--space-sm);
    font-family: var(--font-mono);
    font-size: 11px;
    line-height: 16px;
    color: var(--ds-caption);
}}
.ds-theme-active-icon {{
    display: inline-flex;
    align-items: center;
    color: var(--ds-ink);
}}
[data-testid="stSidebar"] .stButton > button {{
    min-height: 32px !important;
    padding: 0 var(--space-xs) !important;
    font-size: 12px !important;
    border-radius: var(--radius-sm) !important;
}}
[data-testid="stSidebar"] .stButton > button:active {{
    transform: scale(0.95) !important;
}}

/* ---------- Buttons (Primary Ink vs. Secondary Hairline + Toggle Squash) ---------- */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button,
[data-testid="stPopoverButton"],
[data-testid="stPopover"] > button {{
    min-height: 40px;
    padding: 0 var(--space-md);
    border-radius: var(--radius-sm);
    font-family: var(--font-sans);
    font-size: 14px;
    font-weight: 500;
    line-height: 20px;
    letter-spacing: -0.28px;
    transition:
        background var(--dur-fast) ease,
        border-color var(--dur-fast) ease,
        color var(--dur-fast) ease,
        box-shadow var(--dur-fast) ease,
        opacity var(--dur-fast) ease,
        transform var(--dur-fast) var(--ease-spring);
}}

/* Toggle Squash tactile press (#10) */
.stButton > button:active,
.stDownloadButton > button:active,
[data-testid="stFormSubmitButton"] > button:active,
[data-testid="stPopoverButton"]:active,
[data-testid="stPopover"] > button:active,
.ds-squash:active {{
    transform: scale(0.965) !important;
}}

/* Transient pending feedback while server computes real work (#15) */
button[data-hm-busy="true"] {{
    opacity: 0.78 !important;
    cursor: progress !important;
}}

/* Primary CTAs */
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"],
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"] {{
    background: var(--ds-primary) !important;
    color: var(--ds-on-primary) !important;
    border: 1px solid var(--ds-primary) !important;
    box-shadow: 0px 1px 2px rgba(0, 0, 0, 0.08);
}}
.stButton > button[kind="primary"] p,
.stButton > button[data-testid="stBaseButton-primary"] p,
[data-testid="stFormSubmitButton"] > button[kind="primary"] p,
[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] p,
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"] p {{
    color: var(--ds-on-primary) !important;
    font-weight: 500 !important;
}}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover,
[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"]:hover,
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
    background: var(--ds-hover-primary) !important;
    border-color: var(--ds-hover-primary) !important;
}}

/* Secondary actions, Download CSV & Popover triggers */
.stButton > button[kind="secondary"],
.stButton > button[data-testid="stBaseButton-secondary"],
[data-testid="stFormSubmitButton"] > button[kind="secondary"],
[data-testid="stFormSubmitButton"] > button[kind="secondaryFormSubmit"],
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondaryFormSubmit"],
.stDownloadButton > button,
[data-testid="stPopoverButton"],
[data-testid="stPopover"] > button {{
    background: var(--ds-canvas) !important;
    color: var(--ds-ink) !important;
    border: 1px solid var(--ds-hairline) !important;
    box-shadow: 0px 1px 1px rgba(0, 0, 0, 0.02);
}}
.stButton > button[kind="secondary"] p,
.stButton > button[data-testid="stBaseButton-secondary"] p,
[data-testid="stFormSubmitButton"] > button[kind="secondary"] p,
[data-testid="stFormSubmitButton"] > button[kind="secondaryFormSubmit"] p,
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondaryFormSubmit"] p,
.stDownloadButton > button p,
[data-testid="stPopoverButton"] p,
[data-testid="stPopover"] > button p,
[data-testid="stPopoverButton"] svg,
[data-testid="stPopover"] > button svg {{
    color: var(--ds-ink) !important;
    font-weight: 500 !important;
}}
.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="stBaseButton-secondary"]:hover,
.stDownloadButton > button:hover,
[data-testid="stPopoverButton"]:hover,
[data-testid="stPopover"] > button:hover {{
    background: var(--ds-canvas-soft-2) !important;
    border-color: var(--ds-hairline-strong) !important;
}}

/* Disabled & focus states */
.stButton > button:disabled,
.stDownloadButton > button:disabled,
[data-testid="stFormSubmitButton"] > button:disabled {{
    background: var(--ds-canvas-soft-2) !important;
    color: var(--ds-caption) !important;
    border: 1px solid var(--ds-hairline) !important;
    box-shadow: none !important;
    transform: none !important;
    cursor: not-allowed;
}}
.stButton > button:disabled p,
.stDownloadButton > button:disabled p,
[data-testid="stFormSubmitButton"] > button:disabled p {{
    color: var(--ds-caption) !important;
}}
.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible,
[data-testid="stFormSubmitButton"] > button:focus-visible,
[data-testid="stPopoverButton"]:focus-visible,
[data-testid="stPopover"] > button:focus-visible {{
    outline: 2px solid var(--ds-link) !important;
    outline-offset: 2px !important;
}}

/* ---------- Streamlit 1.67.0 React Aria Inputs, TextAreas, NumberInputs ---------- */
[data-testid="stTextInputRootElement"],
[data-testid="stTextAreaRootElement"],
[data-testid="stNumberInputContainer"],
[data-testid="stSelectbox"] .react-aria-Group,
[data-testid="stMultiSelect"] .react-aria-Group {{
    background: var(--ds-canvas) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--ds-ink) !important;
    box-shadow: none !important;
    transition:
        border-color var(--dur-fast) ease,
        box-shadow var(--dur-fast) ease,
        background var(--dur-fast) ease,
        max-width var(--dur-slow) var(--ease-out);
}}

[data-testid="stTextInputRootElement"],
[data-testid="stNumberInputContainer"],
[data-testid="stSelectbox"] .react-aria-Group,
[data-testid="stMultiSelect"] .react-aria-Group {{
    min-height: 40px;
}}

[data-testid="stTextInputRootElement"]:hover,
[data-testid="stTextAreaRootElement"]:hover,
[data-testid="stNumberInputContainer"]:hover,
[data-testid="stSelectbox"] .react-aria-Group:hover,
[data-testid="stSelectbox"] .react-aria-Group[data-hovered],
[data-testid="stMultiSelect"] .react-aria-Group:hover,
[data-testid="stMultiSelect"] .react-aria-Group[data-hovered] {{
    border-color: var(--ds-hairline-strong) !important;
}}

[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stTextAreaRootElement"]:focus-within,
[data-testid="stNumberInputContainer"]:focus-within,
[data-testid="stSelectbox"] .react-aria-Group:focus-within,
[data-testid="stSelectbox"] .react-aria-Group[data-focus-within],
[data-testid="stMultiSelect"] .react-aria-Group:focus-within,
[data-testid="stMultiSelect"] .react-aria-Group[data-focus-within] {{
    border-color: var(--ds-ink) !important;
    box-shadow: 0 0 0 3px var(--ds-focus-ring) !important;
}}

[data-testid="stTextInputRootElement"] input,
[data-testid="stTextInputField"],
[data-testid="stTextAreaRootElement"] textarea,
[data-testid="stNumberInputField"],
[data-testid="stSelectbox"] input,
[data-testid="stMultiSelect"] input,
.react-aria-Input {{
    background: transparent !important;
    color: var(--ds-ink) !important;
    font-family: var(--font-sans) !important;
    font-size: 14px !important;
    caret-color: var(--ds-ink) !important;
}}

[data-testid="stTextInputClearButton"],
[data-testid="stTextInputIcon"],
[data-testid="stNumberInputStepUp"],
[data-testid="stNumberInputStepDown"],
[data-testid="stSelectbox"] button,
[data-testid="stMultiSelect"] button {{
    background: transparent !important;
    color: var(--ds-body) !important;
}}
[data-testid="stTextInputClearButton"]:hover,
[data-testid="stNumberInputStepUp"]:hover,
[data-testid="stNumberInputStepDown"]:hover,
[data-testid="stSelectbox"] button:hover,
[data-testid="stMultiSelect"] button:hover {{
    color: var(--ds-ink) !important;
    background: var(--ds-canvas-soft-2) !important;
}}

[data-testid="stSelectbox"] span,
[data-testid="stSelectbox"] svg,
[data-testid="stSelectbox"] [data-testid="stMarkdownContainer"] p,
[data-testid="stMultiSelect"] svg,
[data-testid="stTextInputRootElement"] svg,
[data-testid="stNumberInputContainer"] svg {{
    color: var(--ds-ink) !important;
    fill: currentColor !important;
}}

[data-testid="stTextInputRootElement"] input::placeholder,
[data-testid="stTextAreaRootElement"] textarea::placeholder,
[data-testid="stSelectbox"] input::placeholder,
[data-testid="stMultiSelect"] input::placeholder,
input::placeholder,
textarea::placeholder {{
    color: var(--ds-mute) !important;
    opacity: 1 !important;
}}

/* Multiselect selected pills (Streamlit 1.67 uses [data-tag]) */
[data-testid="stMultiSelectTagsContainer"] {{
    background: transparent !important;
}}
[data-testid="stMultiSelect"] [data-tag] {{
    background: var(--ds-canvas-soft-2) !important;
    color: var(--ds-ink) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-full) !important;
    font-size: 12px !important;
    line-height: 16px !important;
}}
[data-testid="stMultiSelect"] [data-tag] span,
[data-testid="stMultiSelect"] [data-tag] button,
[data-testid="stMultiSelect"] [data-tag] svg {{
    color: var(--ds-ink) !important;
    fill: currentColor !important;
    background: transparent !important;
}}

/* Search Expand (#17) — smooth width expansion on focus or non-empty value */
[data-testid="stTextInput"]:has(input[placeholder*="Filter"]) [data-testid="stTextInputRootElement"],
[data-testid="stTextInput"].ds-search-input [data-testid="stTextInputRootElement"] {{
    max-width: 320px;
}}
[data-testid="stTextInput"]:has(input[placeholder*="Filter"]) [data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stTextInput"].ds-search-input [data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stTextInput"].ds-search-input.ds-has-value [data-testid="stTextInputRootElement"] {{
    max-width: 100%;
}}

/* ---------- Floating Portal Dropdowns, Popovers, Tooltips & Origin-Aware Menus (#16) ---------- */
[data-testid="stSelectboxVirtualDropdown"],
[data-testid="stMultiSelectDropdown"],
[data-testid="stPopoverBody"],
[data-testid="stMainMenuPopover"],
[data-testid="stMainMenuList"],
[data-testid="stTooltipContent"],
[data-testid="stDialog"] [role="dialog"] {{
    background: var(--ds-canvas) !important;
    color: var(--ds-ink) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--ds-shadow-5) !important;
    transform-origin: var(--hm-menu-origin, top center);
    animation: dsPopoverIn var(--dur-base) var(--ease-out) both;
}}
[data-testid="stPopoverBody"] p,
[data-testid="stPopoverBody"] span,
[data-testid="stPopoverBody"] label,
[data-testid="stTooltipContent"] p,
[data-testid="stMainMenuList"] button {{
    color: var(--ds-ink) !important;
}}
[data-testid="stSelectboxVirtualDropdown"] [role="listbox"],
[data-testid="stMultiSelectDropdown"] [role="listbox"],
[role="listbox"] {{
    background: var(--ds-canvas) !important;
    color: var(--ds-ink) !important;
}}
[data-testid="stSelectboxVirtualDropdown"] [role="option"],
[data-testid="stMultiSelectDropdown"] [role="option"],
[role="option"] {{
    background: transparent !important;
    color: var(--ds-ink) !important;
    font-size: 14px !important;
}}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] *,
[data-testid="stMultiSelectDropdown"] [role="option"] *,
[role="option"] * {{
    color: var(--ds-ink) !important;
}}
[role="option"] [data-item-hl] {{
    border-radius: var(--radius-xs);
    transition: background var(--dur-fast) ease;
}}
[role="option"]:hover,
[role="option"][data-hovered],
[role="option"][data-focused],
[role="option"][aria-selected="true"],
[role="option"]:hover [data-item-hl],
[role="option"][data-hovered] [data-item-hl],
[role="option"][data-focused] [data-item-hl],
[role="option"][aria-selected="true"] [data-item-hl] {{
    background: var(--ds-canvas-soft-2) !important;
    color: var(--ds-ink) !important;
}}

@keyframes dsPopoverIn {{
    from {{ opacity: 0; transform: scale(0.96) translateY(var(--hm-menu-y, -4px)); }}
    to {{ opacity: 1; transform: scale(1) translateY(0); }}
}}

/* ---------- File Uploader + Drag Lift (#4) ---------- */
[data-testid="stFileUploader"] {{
    color: var(--ds-ink) !important;
}}
[data-testid="stFileUploaderDropzone"] {{
    background: var(--ds-canvas) !important;
    border: 1px dashed var(--ds-hairline-strong) !important;
    border-radius: var(--radius-md) !important;
    padding: var(--space-lg) !important;
    color: var(--ds-ink) !important;
    transition:
        background var(--dur-base) ease,
        border-color var(--dur-base) ease,
        transform var(--dur-base) var(--ease-spring),
        box-shadow var(--dur-base) var(--ease-out);
}}
[data-testid="stFileUploaderDropzone"] * {{
    color: var(--ds-body) !important;
}}
[data-testid="stFileUploaderDropzone"]:hover {{
    background: var(--ds-canvas-soft-2) !important;
    border-color: var(--ds-ink) !important;
}}
[data-testid="stFileUploaderDropzone"].ds-drag-active {{
    transform: scale(1.012);
    border-color: var(--ds-link) !important;
    border-style: solid !important;
    background: var(--ds-link-bg-soft) !important;
    box-shadow: var(--ds-shadow-3) !important;
}}
[data-testid="stFileUploaderDropzone"] button {{
    background: var(--ds-canvas) !important;
    color: var(--ds-ink) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-sm) !important;
}}
[data-testid="stFileUploaderDropzone"] button:hover {{
    background: var(--ds-canvas-soft-2) !important;
    border-color: var(--ds-hairline-strong) !important;
}}
[data-testid="stFileUploaderFile"],
[data-testid="stFileUploaderFileName"],
[data-testid="stFileUploaderDeleteBtn"] {{
    color: var(--ds-ink) !important;
    background: transparent !important;
}}

/* ---------- Radio & Checkbox (Streamlit 1.67 React Aria) ---------- */
[data-testid="stRadioGroup"],
[data-testid="stRadio"] > div {{
    gap: var(--space-sm);
}}
[data-testid="stRadioOption"] p,
[data-testid="stRadio"] label p {{
    font-weight: 400 !important;
    color: var(--ds-body) !important;
}}
[data-testid="stRadioOption"][data-selected] p,
[data-testid="stRadioOption"][aria-checked="true"] p {{
    font-weight: 500 !important;
    color: var(--ds-ink) !important;
}}
[data-testid="stCheckbox"] label p {{
    color: var(--ds-ink) !important;
}}

/* ---------- Tabs + Tap Pill Glide (#13, Streamlit 1.67 React Aria) ---------- */
[data-testid="stTabs"] [role="tablist"],
[data-testid="stTabs"] .react-aria-TabList {{
    position: relative !important;
    display: flex !important;
    gap: var(--space-xxs) !important;
    background: var(--ds-canvas-soft-2) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md) !important;
    padding: var(--space-xxs) !important;
    overflow-x: auto !important;
    flex-wrap: nowrap !important;
    scrollbar-width: none;
    border-bottom: 1px solid var(--ds-hairline) !important;
}}
[data-testid="stTabs"] [role="tablist"]::-webkit-scrollbar {{ display: none; }}
[data-testid="stTabs"] [role="tablist"]::after,
[data-testid="stTabs"] [role="tablist"]::before {{
    display: none !important;
    content: none !important;
}}
[data-testid="stTab"],
[data-testid="stTabs"] .react-aria-Tab {{
    position: relative !important;
    z-index: 1 !important;
    flex: 0 0 auto !important;
    height: auto !important;
    min-height: 34px !important;
    border: none !important;
    border-radius: var(--radius-sm) !important;
    padding: var(--space-xs) var(--space-md) !important;
    color: var(--ds-body) !important;
    background: transparent !important;
    font-size: 14px !important;
    font-weight: 400 !important;
    letter-spacing: -0.28px;
    white-space: nowrap !important;
    transition: color var(--dur-fast) ease, transform var(--dur-fast) ease;
}}
[data-testid="stTab"] p,
[data-testid="stTabs"] .react-aria-Tab p {{
    color: inherit !important;
    font-weight: inherit !important;
    margin: 0 !important;
}}
[data-testid="stTab"]:hover,
[data-testid="stTab"][data-hovered] {{
    color: var(--ds-ink) !important;
}}
[data-testid="stTab"]:active {{
    transform: scale(0.97);
}}
[data-testid="stTab"][aria-selected="true"],
[data-testid="stTab"][data-selected] {{
    color: var(--ds-ink) !important;
    font-weight: 500 !important;
    background: var(--ds-canvas) !important;
    box-shadow: var(--ds-tab-active-shadow);
}}
[data-testid="stTabs"] [role="tablist"].ds-has-glide [data-testid="stTab"][aria-selected="true"],
[data-testid="stTabs"] [role="tablist"].ds-has-glide [data-testid="stTab"][data-selected] {{
    background: transparent !important;
    box-shadow: none !important;
}}
.react-aria-SelectionIndicator,
[data-testid="stTab"] [class*="SelectionIndicator"] {{
    display: none !important;
}}
.ds-tab-glide {{
    position: absolute;
    top: 4px;
    left: 0;
    height: calc(100% - 8px);
    background: var(--ds-canvas);
    border-radius: var(--radius-sm);
    box-shadow: var(--ds-tab-active-shadow);
    z-index: 0;
    pointer-events: none;
    transition: transform 220ms var(--ease-spring), width 220ms var(--ease-spring);
}}
[data-testid="stTabsScrollLeft"],
[data-testid="stTabsScrollRight"] {{
    background: var(--ds-canvas-soft-2) !important;
    color: var(--ds-ink) !important;
    border-radius: var(--radius-sm) !important;
}}
[data-testid="stTab"]:focus-visible {{
    outline: 2px solid var(--ds-link) !important;
    outline-offset: 2px !important;
}}
[data-testid="stTabPanel"] {{
    background: transparent !important;
    padding-top: var(--space-md) !important;
}}

/* ---------- Expanders (Expand the Same Element), Status, Code, JSON, Alerts, Forms ---------- */
[data-testid="stExpander"] {{
    background: var(--ds-canvas) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: 0px 1px 1px rgba(0, 0, 0, 0.02);
    overflow: hidden;
    transition: border-color var(--dur-fast) ease, box-shadow var(--dur-fast) ease;
}}
[data-testid="stExpander"]:hover {{
    border-color: var(--ds-hairline-strong) !important;
}}
[data-testid="stExpander"] summary {{
    padding: var(--space-sm) var(--space-md);
    background: var(--ds-canvas) !important;
    color: var(--ds-ink) !important;
    transition: background var(--dur-fast) ease;
}}
[data-testid="stExpander"] summary:hover {{
    background: var(--ds-canvas-soft-2) !important;
}}
[data-testid="stExpander"] summary p {{
    font-weight: 500;
    font-size: 14px;
    color: var(--ds-ink) !important;
    font-variant-numeric: tabular-nums;
}}
[data-testid="stExpander"] summary svg {{
    color: var(--ds-caption) !important;
    transition: transform var(--dur-base) var(--ease-out);
}}
[data-testid="stExpanderDetails"] {{
    background: var(--ds-canvas) !important;
}}
[data-testid="stExpander"] details[open] > div {{
    animation: dsExpandReveal var(--dur-base) var(--ease-out) both;
}}
@keyframes dsExpandReveal {{
    from {{ opacity: 0; transform: translateY(-4px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

[data-testid="stStatusWidget"],
[data-testid="stStatus"] {{
    background: var(--ds-canvas) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md) !important;
    color: var(--ds-ink) !important;
}}
[data-testid="stStatusWidget"] summary,
[data-testid="stStatusWidget"] p,
[data-testid="stStatusWidget"] span {{
    color: var(--ds-ink) !important;
}}

[data-testid="stDataFrame"],
[data-testid="stTable"] {{
    background: var(--ds-canvas) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md);
    overflow: hidden;
}}

[data-testid="stCode"],
[data-testid="stCode"] pre {{
    background: var(--ds-canvas-soft-2) !important;
    color: var(--ds-ink) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-sm) !important;
}}
[data-testid="stCode"] code {{
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
    color: var(--ds-ink) !important;
}}

[data-testid="stJson"] {{
    background: var(--ds-canvas-soft-2) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md);
    padding: var(--space-md);
    font-family: var(--font-mono);
    font-size: 13px;
}}
[data-testid="stJson"] .react-json-view {{
    background: transparent !important;
}}
:root[data-hm-theme="dark"] [data-testid="stJson"] .object-key,
:root[data-hm-theme="dark"] [data-testid="stJson"] .variable-row {{
    color: #ededed !important;
}}
:root[data-hm-theme="dark"] [data-testid="stJson"] .string-value {{
    color: #50e3c2 !important;
}}
:root[data-hm-theme="dark"] [data-testid="stJson"] .variable-value > div {{
    color: #79b8ff !important;
}}
:root[data-hm-theme="dark"] [data-testid="stJson"] .object-size,
:root[data-hm-theme="dark"] [data-testid="stJson"] .brace-row {{
    color: #949494 !important;
}}

[data-testid="stAlertContainer"],
[data-testid="stAlert"] {{
    background: var(--ds-canvas) !important;
    color: var(--ds-ink) !important;
    border-radius: var(--radius-md);
    border: 1px solid var(--ds-hairline) !important;
}}
[data-testid="stAlert"] p {{
    color: var(--ds-ink) !important;
}}
[data-testid="stForm"] {{
    background: var(--ds-canvas) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md);
    padding: var(--space-lg);
}}
[data-testid="stVegaLiteChart"],
[data-testid="stArrowVegaLiteChart"] {{
    background: var(--ds-canvas) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md);
    padding: var(--space-md);
}}
[data-testid="stMetric"] {{
    background: var(--ds-canvas) !important;
    border: 1px solid var(--ds-hairline) !important;
    border-radius: var(--radius-md);
    padding: var(--space-md);
    box-shadow: var(--ds-shadow-2);
}}

/* ---------- Animations: Fade, Pulse, Icon Blur Crossfade, Checkmark Draw ---------- */
@keyframes dsFadeIn {{
    from {{ opacity: 0; transform: translateY(4px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes dsConfirmPulse {{
    0% {{ box-shadow: var(--ds-shadow-1), 0 0 0 0 rgba(41, 188, 155, 0.38); }}
    70% {{ box-shadow: var(--ds-shadow-1), 0 0 0 6px rgba(41, 188, 155, 0); }}
    100% {{ box-shadow: var(--ds-shadow-1), 0 0 0 0 rgba(41, 188, 155, 0); }}
}}
@keyframes dsIconSwap {{
    from {{ opacity: 0; filter: blur(2px); transform: scale(0.9); }}
    to {{ opacity: 1; filter: blur(0); transform: scale(1); }}
}}
@keyframes dsCircleDraw {{
    from {{ stroke-dashoffset: 63; }}
    to {{ stroke-dashoffset: 0; }}
}}
@keyframes dsCheckDraw {{
    from {{ stroke-dashoffset: 18; }}
    to {{ stroke-dashoffset: 0; }}
}}
@keyframes dsShimmer {{
    0% {{ background-position: 200% 0; }}
    100% {{ background-position: -200% 0; }}
}}
@keyframes dsToastIn {{
    from {{ opacity: 0; transform: translateY(10px) scale(0.97); }}
    to {{ opacity: 1; transform: translateY(0) scale(1); }}
}}
@keyframes dsCircularWipe {{
    0% {{
        opacity: 1;
        clip-path: circle(155vmax at var(--wipe-x, 120px) var(--wipe-y, 130px));
    }}
    100% {{
        opacity: 0.98;
        clip-path: circle(0px at var(--wipe-x, 120px) var(--wipe-y, 130px));
    }}
}}

.ds-reveal {{ animation: dsFadeIn var(--dur-base) var(--ease-out) both; }}
.ds-stagger-1 {{ animation-delay: 0ms; }}
.ds-stagger-2 {{ animation-delay: 40ms; }}
.ds-stagger-3 {{ animation-delay: 80ms; }}
.ds-stagger-4 {{ animation-delay: 120ms; }}
.ds-icon-swap {{ animation: dsIconSwap 200ms var(--ease-out) both; }}

/* Dark Mode Circular Wipe Overlay (#1) — mounted directly on document.body via JS */
.ds-wipe-overlay {{
    position: fixed;
    inset: 0;
    z-index: 99999;
    pointer-events: none;
    will-change: clip-path;
    animation: dsCircularWipe var(--dur-wipe) var(--ease-spring) forwards;
}}

/* ---------- Number Odometer (#2) — CSS transition driven by JS prev→new digit ---------- */
.ds-odo {{
    display: inline-flex;
    align-items: baseline;
    font-variant-numeric: tabular-nums;
    line-height: 1em;
}}
.ds-odo-col {{
    display: inline-block;
    height: 1em;
    overflow: hidden;
    vertical-align: top;
}}
.ds-odo-strip {{
    display: flex;
    flex-direction: column;
    line-height: 1em;
    transform: translateY(calc(var(--odo-digit, 0) * -1em));
    transition: transform 420ms var(--ease-spring);
    will-change: transform;
}}
.ds-odo-strip span {{
    display: block;
    height: 1em;
    line-height: 1em;
}}
.ds-odo-static {{
    display: inline-block;
    height: 1em;
    line-height: 1em;
}}

/* ---------- Checkmark Draw & Pulse to Confirm (#8, Principle 1) ---------- */
.ds-success-banner {{
    display: flex;
    align-items: center;
    gap: var(--space-sm);
    padding: var(--space-sm) var(--space-md);
    margin: var(--space-sm) 0 var(--space-md) 0;
    background: var(--ds-canvas);
    border-radius: var(--radius-md);
    border-left: 2px solid var(--ds-cyan-deep);
    box-shadow: var(--ds-shadow-1);
    animation: dsConfirmPulse 650ms ease-out 1, dsFadeIn var(--dur-base) var(--ease-out) both;
}}
.ds-check-svg {{
    width: 24px;
    height: 24px;
    flex-shrink: 0;
    color: var(--ds-cyan-deep);
}}
.ds-check-circle {{
    stroke-dasharray: 63;
    stroke-dashoffset: 63;
    animation: dsCircleDraw 320ms var(--ease-out) forwards;
}}
.ds-check-mark {{
    stroke-dasharray: 18;
    stroke-dashoffset: 18;
    animation: dsCheckDraw 240ms var(--ease-out) 180ms forwards;
}}
.ds-success-msg {{
    font-size: 14px;
    line-height: 20px;
    font-weight: 500;
    color: var(--ds-ink);
}}
.ds-success-detail {{
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
}}

/* ---------- Toast Stack (#6) ---------- */
.ds-toast-stack {{
    position: fixed;
    right: var(--space-lg);
    bottom: var(--space-lg);
    z-index: 9998;
    display: flex;
    flex-direction: column-reverse;
    gap: var(--space-xs);
    max-width: 360px;
    width: calc(100vw - 32px);
    pointer-events: none;
}}
.ds-toast {{
    pointer-events: auto;
    display: flex;
    align-items: flex-start;
    gap: var(--space-xs);
    padding: var(--space-sm) var(--space-md);
    background: var(--ds-canvas);
    color: var(--ds-ink);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-md);
    box-shadow: var(--ds-shadow-5);
    border-left: 3px solid var(--ds-link);
    animation: dsToastIn var(--dur-base) var(--ease-spring) both;
    transition: opacity var(--dur-base) ease, transform var(--dur-base) ease;
}}
.ds-toast-success {{ border-left-color: var(--ds-cyan-deep); }}
.ds-toast-warning {{ border-left-color: var(--ds-warning); }}
.ds-toast-error {{ border-left-color: var(--ds-error); }}
.ds-toast-body {{ flex: 1; min-width: 0; }}
.ds-toast-title {{
    font-family: var(--font-mono);
    font-size: 11px;
    line-height: 16px;
    color: var(--ds-caption);
}}
.ds-toast-msg {{
    font-size: 13px;
    line-height: 18px;
    color: var(--ds-ink);
}}
.ds-toast-close {{
    border: none;
    background: transparent;
    color: var(--ds-caption);
    cursor: pointer;
    padding: 2px;
    border-radius: var(--radius-xs);
    line-height: 1;
}}
.ds-toast-close:hover {{
    color: var(--ds-ink);
    background: var(--ds-canvas-soft-2);
}}

/* ---------- Avatar Fan-out (#5) ---------- */
.ds-avatar-bar {{
    display: flex;
    align-items: center;
    gap: var(--space-md);
    padding: var(--space-xs) var(--space-md);
    margin: var(--space-xs) 0 var(--space-sm) 0;
    background: var(--ds-canvas);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-md);
    flex-wrap: wrap;
}}
.ds-avatar-group {{
    display: inline-flex;
    align-items: center;
    padding: 4px 0;
}}
.ds-avatar {{
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 32px;
    height: 32px;
    border-radius: var(--radius-full);
    background: var(--ds-avatar-bg);
    color: var(--ds-avatar-fg);
    border: 2px solid var(--ds-avatar-ring);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 500;
    margin-left: -10px;
    cursor: default;
    transition:
        margin var(--dur-base) var(--ease-spring),
        transform var(--dur-base) var(--ease-spring),
        box-shadow var(--dur-fast) ease;
}}
.ds-avatar:first-child {{ margin-left: 0; }}
.ds-avatar:nth-child(2n) {{ background: var(--ds-link); color: #ffffff; }}
.ds-avatar:nth-child(3n) {{ background: var(--ds-violet); color: #ffffff; }}
.ds-avatar:nth-child(4n) {{ background: var(--ds-cyan-ink); color: #ffffff; }}
.ds-avatar-more {{
    background: var(--ds-canvas-soft-2) !important;
    color: var(--ds-ink) !important;
}}
.ds-avatar-group:hover .ds-avatar:not(:first-child),
.ds-avatar-group:focus-within .ds-avatar:not(:first-child) {{
    margin-left: 6px;
}}
.ds-avatar:hover,
.ds-avatar:focus-visible {{
    transform: translateY(-2px) scale(1.06);
    z-index: 4;
    box-shadow: var(--ds-shadow-3);
    outline: 2px solid var(--ds-link);
    outline-offset: 1px;
}}
.ds-avatar-meta {{
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
}}

/* ---------- Skeleton Handoff (#14) ---------- */
.ds-skel-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(192px, 1fr));
    gap: var(--space-md);
    margin: var(--space-sm) 0 var(--space-md) 0;
}}
.ds-skel-card {{
    padding: var(--space-md) var(--space-lg);
    background: var(--ds-canvas);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-md);
    display: flex;
    flex-direction: column;
    gap: var(--space-xs);
}}
.ds-skel-line {{
    border-radius: var(--radius-xs);
    background: linear-gradient(90deg, var(--ds-skeleton-base) 25%, var(--ds-skeleton-shine) 50%, var(--ds-skeleton-base) 75%);
    background-size: 200% 100%;
    animation: dsShimmer 1.3s ease-in-out infinite;
}}

/* ---------- Brand Sidebar ---------- */
.ds-brand {{
    display: flex;
    align-items: center;
    gap: var(--space-xs);
    padding: var(--space-xs) var(--space-sm) var(--space-md) var(--space-sm);
    margin: 0 var(--space-xs) var(--space-xs) var(--space-xs);
    border-bottom: 1px solid var(--ds-hairline);
}}
.ds-brand-mark {{
    width: 24px;
    height: 24px;
    color: var(--ds-ink);
    flex-shrink: 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}}
.ds-brand-text {{ display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
.ds-brand-row {{ display: flex; align-items: center; gap: 6px; }}
.ds-brand-name {{
    font-family: var(--font-sans);
    font-size: 16px;
    font-weight: 600;
    letter-spacing: -0.48px;
    color: var(--ds-ink);
    line-height: 20px;
}}
.ds-brand-pill {{
    font-family: var(--font-mono);
    font-size: 10px;
    line-height: 14px;
    color: var(--ds-caption);
    background: var(--ds-canvas-soft-2);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-xs);
    padding: 0 4px;
}}
.ds-brand-sub {{
    font-family: var(--font-mono);
    font-size: 11px;
    line-height: 14px;
    color: var(--ds-caption);
}}
.ds-side-footer {{
    margin: var(--space-md) var(--space-xs) 0 var(--space-xs);
    padding: var(--space-sm);
    background: var(--ds-canvas);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-md);
    display: flex;
    flex-direction: column;
    gap: 6px;
}}
.ds-status-line {{
    display: flex;
    align-items: center;
    gap: 6px;
    font-family: var(--font-mono);
    font-size: 11px;
    line-height: 16px;
    color: var(--ds-ink);
}}
.ds-status-dot {{
    width: 6px;
    height: 6px;
    border-radius: var(--radius-full);
    background: var(--ds-cyan-deep);
    flex-shrink: 0;
}}
.ds-side-note {{
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
    padding-top: 4px;
    border-top: 1px solid var(--ds-hairline);
}}

/* ---------- Hero Band (app.py only — subtle mesh gradient at hero scale) ---------- */
.ds-hero {{
    position: relative;
    overflow: hidden;
    padding: var(--space-xl);
    margin-bottom: var(--space-lg);
    background: var(--ds-canvas);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-lg);
    box-shadow: var(--ds-shadow-1);
}}
.ds-hero::before {{
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    background:
        radial-gradient(460px 240px at 88% 8%, var(--ds-hero-g1), transparent 68%),
        radial-gradient(420px 220px at 74% 0%, var(--ds-hero-g2), transparent 65%),
        radial-gradient(360px 200px at 96% 42%, var(--ds-hero-g3), transparent 65%),
        radial-gradient(320px 180px at 84% 72%, var(--ds-hero-g4), transparent 65%),
        radial-gradient(340px 180px at 66% 18%, var(--ds-hero-g5), transparent 70%);
}}
.ds-hero-inner {{ position: relative; z-index: 1; max-width: 760px; }}
.ds-eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 400;
    line-height: 16px;
    color: var(--ds-caption);
    background: var(--ds-canvas-soft);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-full);
    padding: 4px var(--space-sm);
    margin-bottom: var(--space-md);
}}
.ds-eyebrow-dot {{
    width: 6px;
    height: 6px;
    border-radius: var(--radius-full);
    background: var(--ds-link);
}}
.ds-hero h1 {{
    margin: 0 0 var(--space-xs) 0;
    font-size: 32px;
    line-height: 40px;
    font-weight: 600;
    letter-spacing: -1.28px;
    color: var(--ds-ink) !important;
}}
.ds-hero p {{
    margin: 0;
    font-size: 16px;
    line-height: 24px;
    font-weight: 400;
    color: var(--ds-body);
}}

/* ---------- Compact Sub-Page Header ---------- */
.ds-page-header {{
    padding: 0 0 var(--space-md) 0;
    margin-bottom: var(--space-lg);
    border-bottom: 1px solid var(--ds-hairline);
}}
.ds-page-eyebrow {{
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 400;
    line-height: 16px;
    color: var(--ds-caption) !important;
    margin-bottom: var(--space-xs);
}}
.ds-page-title {{
    margin: 0 0 4px 0;
    font-family: var(--font-sans);
    font-size: 32px;
    line-height: 40px;
    font-weight: 600;
    letter-spacing: -1.28px;
    color: var(--ds-ink) !important;
}}
.ds-page-subtitle {{
    margin: 0;
    font-size: 14px;
    line-height: 20px;
    letter-spacing: -0.28px;
    color: var(--ds-body);
    max-width: 760px;
}}

/* ---------- Section Heading ---------- */
.ds-section {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--space-sm);
    padding-bottom: var(--space-xs);
    margin: var(--space-lg) 0 var(--space-sm) 0;
    border-bottom: 1px solid var(--ds-hairline);
}}
.ds-section-title {{
    font-family: var(--font-sans);
    font-size: 20px;
    line-height: 28px;
    font-weight: 600;
    letter-spacing: -0.6px;
    color: var(--ds-ink);
}}
.ds-section-meta {{
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
    white-space: nowrap;
}}

/* ---------- Step Indicator ---------- */
.ds-steps {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-xs);
    padding: var(--space-sm) var(--space-md);
    margin: var(--space-xs) 0 var(--space-md) 0;
    background: var(--ds-canvas);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-md);
}}
.ds-step {{
    display: inline-flex;
    align-items: center;
    gap: var(--space-xs);
    font-size: 13px;
    line-height: 20px;
    color: var(--ds-caption);
}}
.ds-step-num {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 24px;
    height: 24px;
    padding: 0 6px;
    border-radius: var(--radius-full);
    font-family: var(--font-mono);
    font-size: 11px;
    line-height: 16px;
    background: var(--ds-canvas-soft-2);
    color: var(--ds-caption);
    border: 1px solid var(--ds-hairline);
}}
.ds-step-active {{ color: var(--ds-ink); font-weight: 500; }}
.ds-step-active .ds-step-num {{
    background: var(--ds-canvas);
    color: var(--ds-ink);
    border-color: var(--ds-ink);
}}
.ds-step-done {{ color: var(--ds-ink); font-weight: 500; }}
.ds-step-done .ds-step-num {{
    background: var(--ds-primary);
    color: var(--ds-on-primary);
    border-color: var(--ds-primary);
}}
.ds-step-sep {{
    width: 20px;
    height: 1px;
    background: var(--ds-hairline-strong);
    opacity: 0.45;
}}

/* ---------- Metric Cards ---------- */
.ds-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(192px, 1fr));
    gap: var(--space-md);
    margin: var(--space-sm) 0 var(--space-lg) 0;
}}
.ds-card {{
    padding: var(--space-md) var(--space-lg);
    background: var(--ds-canvas);
    border-radius: var(--radius-md);
    box-shadow: var(--ds-shadow-2);
    transition: box-shadow var(--dur-base) ease, transform var(--dur-base) ease;
    min-width: 0;
}}
.ds-card:hover {{
    box-shadow: var(--ds-shadow-3);
    transform: translateY(-1px);
}}
.ds-card-label {{
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    font-weight: 400;
    color: var(--ds-caption);
    margin-bottom: var(--space-xs);
}}
.ds-card-value {{
    font-family: var(--font-sans);
    font-size: 28px;
    line-height: 34px;
    font-weight: 600;
    letter-spacing: -0.96px;
    color: var(--ds-ink);
    font-variant-numeric: tabular-nums;
    word-break: break-word;
}}
.ds-card-value small {{
    font-size: 14px;
    line-height: 20px;
    font-weight: 400;
    letter-spacing: 0;
    color: var(--ds-caption);
}}
.ds-card-caption {{
    margin-top: var(--space-xs);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
}}
.ds-card.ds-meta .ds-card-value {{
    font-size: 15px;
    line-height: 22px;
    font-weight: 500;
    letter-spacing: -0.28px;
}}
.ds-card.ds-featured {{
    background: var(--ds-featured-bg);
    border-radius: var(--radius-lg);
    box-shadow: var(--ds-shadow-3);
}}
.ds-card.ds-featured .ds-card-label {{ color: var(--ds-featured-label); }}
.ds-card.ds-featured .ds-card-value {{ color: var(--ds-featured-fg); }}
.ds-card.ds-featured .ds-card-value small {{ color: var(--ds-featured-label); }}
.ds-card.ds-featured .ds-card-caption {{ color: var(--ds-featured-caption); }}

/* ---------- Badges, Skill Chips & Progress ---------- */
.ds-badge {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px var(--space-xs);
    border-radius: var(--radius-full);
    font-family: var(--font-sans);
    font-size: 12px;
    line-height: 16px;
    font-weight: 500;
    white-space: nowrap;
}}
.ds-badge-high {{ background: var(--ds-cyan-soft); color: var(--ds-cyan-ink); }}
.ds-badge-mid {{ background: var(--ds-warning-soft); color: var(--ds-warning-deep); }}
.ds-badge-low {{ background: var(--ds-error-soft); color: var(--ds-error-deep); }}
.ds-badge-info {{ background: var(--ds-link-bg-soft); color: var(--ds-link-deep); }}
.ds-badge-violet {{ background: var(--ds-violet-soft); color: var(--ds-violet-deep); }}
.ds-badge-neutral {{
    background: var(--ds-canvas-soft-2);
    color: var(--ds-body);
    border: 1px solid var(--ds-hairline);
}}
.ds-dot {{ width: 6px; height: 6px; border-radius: var(--radius-full); flex-shrink: 0; }}
.ds-dot-match {{ background: var(--ds-cyan-deep); }}
.ds-dot-miss {{ background: var(--ds-error); }}
.ds-dot-pref {{ background: var(--ds-violet); }}

.ds-chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin: var(--space-xs) 0 var(--space-sm) 0; }}
.ds-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    border-radius: var(--radius-full);
    font-size: 12px;
    line-height: 16px;
    font-weight: 500;
}}
.ds-chip-match {{
    background: var(--ds-cyan-soft);
    color: var(--ds-cyan-ink);
    border: 1px solid var(--ds-chip-match-border);
}}
.ds-chip-miss {{
    background: var(--ds-error-soft);
    color: var(--ds-error-deep);
    border: 1px solid var(--ds-chip-miss-border);
}}
.ds-chip-preferred {{
    background: var(--ds-violet-soft);
    color: var(--ds-violet-deep);
    border: 1px solid var(--ds-chip-pref-border);
}}
.ds-chip-neutral {{
    background: var(--ds-canvas-soft-2);
    color: var(--ds-body);
    border: 1px solid var(--ds-hairline);
}}
.ds-empty-inline {{
    font-size: 13px;
    line-height: 20px;
    color: var(--ds-caption);
    font-style: italic;
    margin: 4px 0 var(--space-xs) 0;
}}

.ds-progress-wrap {{ margin: var(--space-xs) 0 var(--space-md) 0; }}
.ds-progress-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
}}
.ds-progress-track {{
    width: 100%;
    height: 6px;
    background: var(--ds-hairline);
    border-radius: var(--radius-full);
    overflow: hidden;
}}
.ds-progress-fill {{
    height: 100%;
    border-radius: var(--radius-full);
    transition: width 350ms var(--ease-out);
}}

/* ---------- Panels, Notice, Skill Card & Empty State ---------- */
.ds-panel {{
    padding: var(--space-md) var(--space-lg);
    margin: var(--space-xs) 0 var(--space-md) 0;
    background: var(--ds-canvas);
    border-radius: var(--radius-md);
    box-shadow: var(--ds-shadow-1);
    border-left: 2px solid var(--ds-ink);
    color: var(--ds-ink);
    font-size: 14px;
    line-height: 22px;
}}
.ds-panel-title {{
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
    margin-bottom: 4px;
}}
.ds-notice {{
    padding: var(--space-sm) var(--space-md);
    margin: var(--space-md) 0;
    background: var(--ds-warning-soft);
    border: 1px solid var(--ds-notice-border);
    border-radius: var(--radius-md);
    color: var(--ds-ink);
    font-size: 13px;
    line-height: 20px;
}}
.ds-notice-title {{
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-warning-deep);
    font-weight: 500;
    margin-bottom: 2px;
}}
.ds-skill-card {{
    padding: var(--space-md);
    background: var(--ds-canvas);
    border-radius: var(--radius-md);
    box-shadow: var(--ds-shadow-1);
    height: 100%;
}}
.ds-skill-card-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: var(--space-xs);
    margin-bottom: var(--space-xs);
    border-bottom: 1px solid var(--ds-hairline);
    font-size: 14px;
    font-weight: 500;
    color: var(--ds-ink);
}}
.ds-skill-sublabel {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: var(--font-mono);
    font-size: 11px;
    line-height: 16px;
    color: var(--ds-caption);
    margin-top: var(--space-xs);
}}
.ds-empty-state {{
    padding: var(--space-xl) var(--space-lg);
    margin: var(--space-sm) 0;
    background: var(--ds-canvas);
    border: 1px dashed var(--ds-hairline-strong);
    border-radius: var(--radius-lg);
    text-align: center;
}}
.ds-empty-title {{
    font-size: 16px;
    line-height: 24px;
    font-weight: 600;
    letter-spacing: -0.28px;
    color: var(--ds-ink);
    margin-bottom: 4px;
}}
.ds-empty-desc {{
    font-size: 14px;
    line-height: 20px;
    color: var(--ds-body);
    max-width: 520px;
    margin: 0 auto;
}}

/* ---------- Comparison Grid & Matrix Table ---------- */
.ds-comp-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: var(--space-md);
    margin: var(--space-sm) 0 var(--space-lg) 0;
}}
.ds-comp-card {{
    display: flex;
    flex-direction: column;
    padding: var(--space-lg);
    background: var(--ds-canvas);
    border-radius: var(--radius-lg);
    box-shadow: var(--ds-shadow-2);
    border-top: 2px solid var(--ds-hairline);
    min-width: 0;
    transition: box-shadow var(--dur-base) ease;
}}
.ds-comp-card:hover {{ box-shadow: var(--ds-shadow-3); }}
.ds-comp-card.ds-comp-top {{ border-top: 2px solid var(--ds-primary); }}
.ds-comp-rank-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--space-xs);
    margin-bottom: var(--space-xs);
}}
.ds-comp-rank {{
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    color: var(--ds-caption);
}}
.ds-comp-name {{
    font-size: 20px;
    line-height: 28px;
    font-weight: 600;
    letter-spacing: -0.6px;
    color: var(--ds-ink);
    margin-bottom: var(--space-sm);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}
.ds-comp-score-row {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--space-xs);
    margin-bottom: 6px;
}}
.ds-comp-score {{
    font-size: 32px;
    line-height: 36px;
    font-weight: 600;
    letter-spacing: -1.28px;
    color: var(--ds-ink);
    font-variant-numeric: tabular-nums;
}}
.ds-comp-score small {{
    font-size: 13px;
    font-weight: 400;
    letter-spacing: 0;
    color: var(--ds-caption);
}}
.ds-comp-metrics {{
    margin: var(--space-sm) 0;
    border-top: 1px solid var(--ds-hairline);
}}
.ds-comp-metric-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 0;
    border-bottom: 1px solid var(--ds-hairline);
    font-size: 13px;
    line-height: 18px;
}}
.ds-comp-metric-row span:first-child {{ color: var(--ds-body); }}
.ds-comp-metric-row span:last-child {{
    font-family: var(--font-mono);
    font-size: 12px;
    color: var(--ds-ink);
    font-variant-numeric: tabular-nums;
}}
.ds-comp-note {{
    margin-top: auto;
    padding-top: var(--space-sm);
    font-size: 12px;
    line-height: 18px;
    color: var(--ds-caption);
}}

.ds-table-wrap {{
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    background: var(--ds-canvas);
    border: 1px solid var(--ds-hairline);
    border-radius: var(--radius-md);
    margin: var(--space-sm) 0 var(--space-md) 0;
}}
.ds-table {{ width: 100%; border-collapse: collapse; font-size: 14px; line-height: 20px; }}
.ds-table th {{
    background: var(--ds-canvas-soft-2);
    color: var(--ds-caption);
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 16px;
    font-weight: 400;
    text-align: left;
    padding: var(--space-sm) var(--space-md);
    border-bottom: 1px solid var(--ds-hairline);
    white-space: nowrap;
}}
.ds-table td {{
    padding: var(--space-xs) var(--space-md);
    border-bottom: 1px solid var(--ds-hairline);
    color: var(--ds-ink);
    vertical-align: middle;
}}
.ds-table tr:last-child td {{ border-bottom: none; }}
.ds-table tbody tr:hover {{ background: var(--ds-canvas-soft-2); }}
.ds-table-skill {{ font-weight: 500; color: var(--ds-ink); white-space: nowrap; }}

/* ---------- Responsive Breakpoints ---------- */
@media (max-width: 959px) {{
    .ds-grid, .ds-comp-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .block-container {{ padding: var(--space-md) 20px var(--space-3xl) 20px; }}
}}
@media (max-width: 599px) {{
    .block-container {{ padding: var(--space-md) var(--space-md) var(--space-2xl) var(--space-md); }}
    .ds-hero {{ padding: var(--space-lg) var(--space-md); }}
    .ds-hero h1, .ds-page-title {{
        font-size: 24px;
        line-height: 32px;
        letter-spacing: -0.96px;
    }}
    .ds-grid, .ds-comp-grid {{ grid-template-columns: 1fr; gap: var(--space-sm); }}
    .ds-section {{ flex-direction: column; align-items: flex-start; gap: 2px; }}
    .ds-toast-stack {{ right: var(--space-md); bottom: var(--space-md); }}
    [data-testid="stTextInput"]:has(input[placeholder*="Filter"]) [data-testid="stTextInputRootElement"],
    [data-testid="stTextInput"].ds-search-input [data-testid="stTextInputRootElement"] {{ max-width: 100%; }}
    .stButton > button,
    .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button,
    [data-testid="stPopoverButton"],
    [data-testid="stPopover"] > button {{ min-height: 44px; }}
}}

/* ---------- Reduced Motion ---------- */
@media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
        animation: none !important;
        transition: none !important;
    }}
    .ds-wipe-overlay {{ display: none !important; }}
    .ds-check-circle, .ds-check-mark {{ stroke-dashoffset: 0 !important; }}
    .ds-odo-strip {{ transition: none !important; }}
}}
</style>
"""


# ---------------------------------------------------------------------------
# Internal Compact HTML Renderer
# ---------------------------------------------------------------------------
def _render(markup: str) -> None:
    """Compact HTML to one line so Markdown never treats 4-space indentation as code."""
    compact = " ".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Progressive Enhancement JS (Zero dependencies, deterministic replay, leak-free)
# ---------------------------------------------------------------------------
def mount_interactions() -> None:
    """Mount lightweight, idempotent JS enhancers for the Streamlit 1.67 DOM."""
    mode = get_theme_mode()
    wipe_nonce = int(st.session_state.get("hm_wipe_nonce", 0))
    render_seq = int(st.session_state.get("hm_render_seq", 0)) + 1
    st.session_state["hm_render_seq"] = render_seq
    if st.session_state.get("hm_wipe_pending", False):
        st.session_state["hm_wipe_pending"] = False

    js = f"""
    <script>
    (function() {{
      // render_seq={render_seq} wipe_nonce={wipe_nonce} mode={mode}
      try {{
        const win = window;
        const doc = document;
        if (!doc || !win) return;

        // Clean up previous rerun's listeners/observers (never abort an active wipe).
        if (Array.isArray(win.__hmCleanups)) {{
          win.__hmCleanups.forEach(fn => {{ try {{ fn(); }} catch (_) {{}} }});
        }}
        win.__hmCleanups = [];
        const addCleanup = (fn) => win.__hmCleanups.push(fn);

        const prefersReduced = win.matchMedia && win.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const finePointer = win.matchMedia && win.matchMedia('(hover: hover) and (pointer: fine)').matches;
        const mode = {json.dumps(mode)};
        const wipeNonce = {wipe_nonce};

        // ------------------------------------------------------------------
        // Theme Sync: data-hm-theme + localStorage + OS media + Emotion ThemeContext
        // ------------------------------------------------------------------
        const getOsTheme = () =>
          win.matchMedia && win.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
        const resolveTheme = (m) => (m === 'system' ? getOsTheme() : m);

        const isDarkColor = (c) => {{
          if (!c || typeof c !== 'string') return false;
          const s = c.trim().toLowerCase();
          if (s.startsWith('#')) {{
            const h = s.length === 4 ? s[1] + s[1] : s.slice(1, 3);
            const r = parseInt(h, 16);
            return Number.isFinite(r) && r < 80;
          }}
          const m = s.match(/rgba?\\(\\s*(\\d+)/);
          return m ? parseInt(m[1], 10) < 80 : false;
        }};

        const syncStreamlitEmotionTheme = (targetMode) => {{
          try {{
            const labelMap = {{ light: 'Light', dark: 'Dark', system: 'System' }};
            const nameMap = {{ light: 'Custom Theme Light', dark: 'Custom Theme Dark', system: 'Custom Theme Auto' }};
            const label = labelMap[targetMode] || 'Light';
            const targetName = nameMap[targetMode] || 'Custom Theme Light';
            const p = win.location.pathname || '/';
            try {{
              win.localStorage.setItem('stActiveTheme-' + p + '-v2', JSON.stringify(label));
              win.localStorage.setItem('stActiveTheme-/-v2', JSON.stringify(label));
              win.localStorage.setItem('hm_theme', targetMode);
            }} catch (_) {{}}

            const rootEl = doc.getElementById('root');
            if (!rootEl) return;
            const fiberKey = Object.keys(rootEl).find(
              k => k.startsWith('__reactContainer$') || k.startsWith('__reactFiber$')
            );
            if (!fiberKey) return;
            const start = rootEl[fiberKey];
            const queue = [start];
            const seen = new Set();
            let steps = 0;
            while (queue.length && steps < 4000) {{
              steps += 1;
              const node = queue.shift();
              if (!node || seen.has(node)) continue;
              seen.add(node);
              const props = node.memoizedProps;
              if (props && props.theme && typeof props.theme.setTheme === 'function' && Array.isArray(props.theme.availableThemes)) {{
                const tCtx = props.theme;
                const wanted = tCtx.availableThemes.find(t => t && t.name === targetName);
                const curName = tCtx.activeTheme && tCtx.activeTheme.name;
                if (wanted && curName !== targetName) {{
                  tCtx.setTheme(wanted);
                }} else if (wanted && targetMode === 'system') {{
                  // Refresh Custom Theme Auto if OS preference flipped
                  const curBg = (tCtx.activeTheme && tCtx.activeTheme.emotion && tCtx.activeTheme.emotion.colors && tCtx.activeTheme.emotion.colors.bgColor) || '';
                  const wantDark = getOsTheme() === 'dark';
                  const isDarkBg = isDarkColor(curBg);
                  if (wantDark !== isDarkBg) {{
                    tCtx.setTheme(wanted);
                  }}
                }}
                return;
              }}
              if (node.child) queue.push(node.child);
              if (node.sibling) queue.push(node.sibling);
            }}
          }} catch (_) {{}}
        }};

        const syncOsQueryParam = (osTheme) => {{
          try {{
            if (mode !== 'system') return;
            const url = new URL(win.location.href);
            if (url.searchParams.get('os_theme') !== osTheme) {{
              url.searchParams.set('os_theme', osTheme);
              win.history.replaceState(null, '', url.toString());
            }}
          }} catch (_) {{}}
        }};

        const applyRootThemeAttr = (resolved) => {{
          doc.documentElement.setAttribute('data-hm-theme', resolved);
          doc.documentElement.style.colorScheme = resolved;
        }};

        const osThemeNow = getOsTheme();
        const resolvedNow = resolveTheme(mode);

        // ------------------------------------------------------------------
        // Dark Mode Circular Wipe (#1) — deterministic replay on every change
        // ------------------------------------------------------------------
        if (typeof win.__hmLastWipeNonce !== 'number') {{
          win.__hmLastWipeNonce = wipeNonce;
          win.__hmPrevResolved = resolvedNow;
          applyRootThemeAttr(resolvedNow);
          syncStreamlitEmotionTheme(mode);
          syncOsQueryParam(osThemeNow);
        }} else if (wipeNonce > win.__hmLastWipeNonce) {{
          win.__hmLastWipeNonce = wipeNonce;
          let pending = win.__hmPendingWipe || null;
          if (!pending) {{
            try {{
              const raw = win.sessionStorage.getItem('hm_wipe_origin');
              if (raw) pending = JSON.parse(raw);
            }} catch (_) {{}}
          }}
          win.__hmPendingWipe = null;
          const prevResolved = (pending && pending.prevResolved) || win.__hmPrevResolved || 'light';
          const fallbackBg = prevResolved === 'dark' ? '#0a0a0a' : '#fafafa';
          const rawBg = pending && pending.prevBg ? pending.prevBg : '';
          const prevBg = (!rawBg || rawBg === 'rgba(0, 0, 0, 0)' || rawBg === 'transparent') ? fallbackBg : rawBg;

          // Update actual theme first so the shrinking wipe overlay reveals the new theme
          applyRootThemeAttr(resolvedNow);
          syncStreamlitEmotionTheme(mode);
          syncOsQueryParam(osThemeNow);

          if (!prefersReduced && prevResolved !== resolvedNow) {{
            if (typeof win.__hmActiveWipeFinish === 'function') {{
              try {{ win.__hmActiveWipeFinish(); }} catch (_) {{}}
            }}
            doc.querySelectorAll('.ds-wipe-overlay').forEach(n => n.remove());

            const overlay = doc.createElement('div');
            overlay.className = 'ds-wipe-overlay';
            overlay.dataset.wipeNonce = String(wipeNonce);
            const wx = (pending && typeof pending.x === 'number') ? pending.x : 120;
            const wy = (pending && typeof pending.y === 'number') ? pending.y : 160;
            overlay.style.background = prevBg;
            overlay.style.setProperty('--wipe-x', wx + 'px');
            overlay.style.setProperty('--wipe-y', wy + 'px');
            doc.body.appendChild(overlay);
            void overlay.offsetWidth;

            win.__hmWipeActive = true;
            let done = false;
            const finishWipe = () => {{
              if (done) return;
              done = true;
              win.__hmWipeActive = false;
              win.__hmActiveWipeFinish = null;
              overlay.removeEventListener('animationend', finishWipe);
              overlay.removeEventListener('animationcancel', finishWipe);
              overlay.remove();
            }};
            win.__hmActiveWipeFinish = finishWipe;
            overlay.addEventListener('animationend', finishWipe, {{ once: true }});
            overlay.addEventListener('animationcancel', finishWipe, {{ once: true }});
            win.setTimeout(finishWipe, 560);
          }}
          win.__hmPrevResolved = resolvedNow;
        }} else {{
          applyRootThemeAttr(resolvedNow);
          syncStreamlitEmotionTheme(mode);
          syncOsQueryParam(osThemeNow);
          win.__hmPrevResolved = resolvedNow;
        }}

        // Watch live OS color-scheme changes while in System mode
        if (win.matchMedia) {{
          const mq = win.matchMedia('(prefers-color-scheme: dark)');
          const onMqChange = () => {{
            const nextOs = mq.matches ? 'dark' : 'light';
            if (mode === 'system') {{
              applyRootThemeAttr(nextOs);
              syncStreamlitEmotionTheme('system');
              syncOsQueryParam(nextOs);
              win.__hmPrevResolved = nextOs;
            }}
          }};
          if (mq.addEventListener) {{
            mq.addEventListener('change', onMqChange);
            addCleanup(() => mq.removeEventListener('change', onMqChange));
          }}
        }}

        // Capture exact origin & pre-switch surface color on sidebar theme button click/key
        const isThemeBtn = (el) => {{
          const btn = el && el.closest ? el.closest('[data-testid="stSidebar"] button') : null;
          if (!btn) return null;
          const label = (btn.textContent || '').trim().toLowerCase();
          return (label === 'light' || label === 'dark' || label === 'system') ? btn : null;
        }};
        const captureOrigin = (btn, x, y) => {{
          const appEl = doc.querySelector('[data-testid="stAppViewContainer"]') || doc.body;
          const info = {{
            x: x,
            y: y,
            prevResolved: doc.documentElement.getAttribute('data-hm-theme') || resolvedNow,
            prevBg: win.getComputedStyle(appEl).backgroundColor,
            ts: Date.now(),
          }};
          win.__hmPendingWipe = info;
          try {{ win.sessionStorage.setItem('hm_wipe_origin', JSON.stringify(info)); }} catch (_) {{}}
        }};
        const onThemePointerDown = (e) => {{
          const btn = isThemeBtn(e.target);
          if (!btn) return;
          if (win.__hmWipeActive) {{
            e.preventDefault();
            e.stopPropagation();
            return;
          }}
          captureOrigin(btn, e.clientX, e.clientY);
        }};
        const onThemeKeyDown = (e) => {{
          if (e.key !== 'Enter' && e.key !== ' ') return;
          const btn = isThemeBtn(e.target);
          if (!btn) return;
          if (win.__hmWipeActive) {{
            e.preventDefault();
            e.stopPropagation();
            return;
          }}
          const r = btn.getBoundingClientRect();
          captureOrigin(btn, r.left + r.width / 2, r.top + r.height / 2);
        }};
        doc.addEventListener('pointerdown', onThemePointerDown, true);
        doc.addEventListener('keydown', onThemeKeyDown, true);
        addCleanup(() => {{
          doc.removeEventListener('pointerdown', onThemePointerDown, true);
          doc.removeEventListener('keydown', onThemeKeyDown, true);
        }});

        // ------------------------------------------------------------------
        // Idempotent DOM Enhancer (runs immediately + on streamed delta nodes)
        // ------------------------------------------------------------------
        win.__hmOdoState = win.__hmOdoState || new Map();
        const pagePath = win.location.pathname || '/';
        if (win.__hmDecodedPath !== pagePath) {{
          win.__hmDecodedPath = pagePath;
          win.__hmDecoded = new Set();
        }}
        win.__hmDecoded = win.__hmDecoded || new Set();

        const boundZones = new WeakSet();
        const boundTabLists = new WeakSet();
        const boundSearches = new WeakSet();
        const boundToasts = new WeakSet();

        const enhanceDom = () => {{
          // Number Odometer (#2) — animate prev digit → new digit (up or down)
          doc.querySelectorAll('.ds-odo').forEach((odo, odoIdx) => {{
            const odoKey = odo.getAttribute('data-odo-key') || ('odo-' + odoIdx);
            odo.querySelectorAll('.ds-odo-strip').forEach((strip, colIdx) => {{
              const target = parseInt(strip.getAttribute('data-odo-digit') || '0', 10);
              const stateKey = pagePath + '::' + odoKey + '::' + colIdx;
              const prev = win.__hmOdoState.has(stateKey) ? win.__hmOdoState.get(stateKey) : 0;
              if (strip.dataset.hmOdoApplied === String(target) && prev === target) return;

              if (!prefersReduced && prev !== target) {{
                strip.style.transition = 'none';
                strip.style.setProperty('--odo-digit', String(prev));
                void strip.offsetHeight;
                strip.style.transition = '';
                strip.style.setProperty('--odo-digit', String(target));
              }} else {{
                strip.style.setProperty('--odo-digit', String(target));
              }}
              win.__hmOdoState.set(stateKey, target);
              strip.dataset.hmOdoApplied = String(target);
            }});
          }});

          // Text Decode (#3) — decode once per page visit (resets on route change)
          if (!prefersReduced) {{
            const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
            doc.querySelectorAll('[data-ds-decode="true"]').forEach((el) => {{
              const finalText = el.getAttribute('aria-label') || el.textContent || '';
              if (!finalText || win.__hmDecoded.has(finalText)) return;
              win.__hmDecoded.add(finalText);
              let frame = 0;
              const totalFrames = 14;
              const id = win.setInterval(() => {{
                frame += 1;
                const settled = Math.floor((frame / totalFrames) * finalText.length);
                let out = '';
                for (let i = 0; i < finalText.length; i++) {{
                  const ch = finalText[i];
                  if (i < settled || ch === ' ' || ch === '·' || ch === '-') {{
                    out += ch;
                  }} else {{
                    out += chars[(i * 7 + frame * 3) % chars.length];
                  }}
                }}
                el.textContent = out;
                if (frame >= totalFrames) {{
                  el.textContent = finalText;
                  win.clearInterval(id);
                }}
              }}, 24);
              addCleanup(() => {{
                win.clearInterval(id);
                el.textContent = finalText;
              }});
            }});
          }}

          // Checkmark Draw (#8) & Pulse to Confirm — replay per op_nonce
          if (!prefersReduced) {{
            doc.querySelectorAll('.ds-success-banner').forEach((banner) => {{
              const opNonce = banner.getAttribute('data-op-nonce') || '0';
              if (banner.dataset.playedNonce === opNonce) return;
              banner.dataset.playedNonce = opNonce;
              const animTargets = [banner, ...banner.querySelectorAll('.ds-check-circle, .ds-check-mark')];
              animTargets.forEach((node) => {{ node.style.animation = 'none'; }});
              void banner.offsetWidth;
              animTargets.forEach((node) => {{ node.style.animation = ''; }});
            }});
          }}

          // Drag Lift (#4) — elevate dropzone on drag, reset on drop/end/blur
          doc.querySelectorAll('[data-testid="stFileUploaderDropzone"]').forEach((zone) => {{
            if (boundZones.has(zone)) return;
            boundZones.add(zone);
            let depth = 0;
            const reset = () => {{ depth = 0; zone.classList.remove('ds-drag-active'); }};
            const onEnter = () => {{ depth += 1; zone.classList.add('ds-drag-active'); }};
            const onOver = () => {{ zone.classList.add('ds-drag-active'); }};
            const onLeave = () => {{ depth = Math.max(0, depth - 1); if (depth === 0) zone.classList.remove('ds-drag-active'); }};
            zone.addEventListener('dragenter', onEnter);
            zone.addEventListener('dragover', onOver);
            zone.addEventListener('dragleave', onLeave);
            zone.addEventListener('drop', reset);
            zone.addEventListener('dragend', reset);
            win.addEventListener('blur', reset);
            addCleanup(() => {{
              zone.removeEventListener('dragenter', onEnter);
              zone.removeEventListener('dragover', onOver);
              zone.removeEventListener('dragleave', onLeave);
              zone.removeEventListener('drop', reset);
              zone.removeEventListener('dragend', reset);
              win.removeEventListener('blur', reset);
            }});
          }});

          // Tap Pill Glide (#13) — Streamlit 1.67 React Aria tablist + MutationObserver
          doc.querySelectorAll('[data-testid="stTabs"] [role="tablist"], [data-testid="stTabs"] .react-aria-TabList').forEach((list) => {{
            if (boundTabLists.has(list)) return;
            boundTabLists.add(list);
            let pill = list.querySelector('.ds-tab-glide');
            if (!pill) {{
              pill = doc.createElement('div');
              pill.className = 'ds-tab-glide';
              list.insertBefore(pill, list.firstChild);
            }}
            list.classList.add('ds-has-glide');
            const syncPill = () => {{
              const active =
                list.querySelector('[data-testid="stTab"][aria-selected="true"]') ||
                list.querySelector('[data-testid="stTab"][data-selected]') ||
                list.querySelector('.react-aria-Tab[aria-selected="true"]');
              if (!active) return;
              pill.style.width = active.offsetWidth + 'px';
              pill.style.transform = `translateX(${{active.offsetLeft}}px)`;
            }};
            syncPill();
            const rafId = win.requestAnimationFrame(syncPill);
            addCleanup(() => win.cancelAnimationFrame(rafId));

            const onClick = () => {{
              const t = win.setTimeout(syncPill, 20);
              addCleanup(() => win.clearTimeout(t));
            }};
            list.addEventListener('click', onClick);
            addCleanup(() => list.removeEventListener('click', onClick));

            if (win.MutationObserver) {{
              const mo = new win.MutationObserver(syncPill);
              mo.observe(list, {{
                subtree: true,
                attributes: true,
                attributeFilter: ['aria-selected', 'data-selected'],
              }});
              addCleanup(() => mo.disconnect());
            }}
            if (win.ResizeObserver) {{
              const ro = new win.ResizeObserver(syncPill);
              ro.observe(list);
              addCleanup(() => ro.disconnect());
            }}
          }});

          // Search Expand (#17) — mark filter inputs, keep expanded when non-empty, Escape blurs
          doc.querySelectorAll('[data-testid="stTextInput"]').forEach((wrap) => {{
            if (boundSearches.has(wrap)) return;
            const input = wrap.querySelector('input');
            if (!input) return;
            const ph = (input.getAttribute('placeholder') || '').toLowerCase();
            if (!ph.includes('filter') && !ph.includes('search')) return;
            boundSearches.add(wrap);
            wrap.classList.add('ds-search-input');
            const syncVal = () => wrap.classList.toggle('ds-has-value', input.value.trim().length > 0);
            syncVal();
            const onKey = (e) => {{ if (e.key === 'Escape') input.blur(); }};
            input.addEventListener('input', syncVal);
            input.addEventListener('keydown', onKey);
            addCleanup(() => {{
              input.removeEventListener('input', syncVal);
              input.removeEventListener('keydown', onKey);
            }});
          }});

          // Toast Stack (#6) — render into a React-independent portal on document.body
          // so toast.remove() never conflicts with Streamlit's Virtual DOM reconciliation.
          win.__hmShownToastIds = win.__hmShownToastIds || new Set();
          doc.querySelectorAll('.ds-toast-queue .ds-toast-item').forEach((item) => {{
            const tid = item.getAttribute('data-toast-id') || '';
            if (!tid || win.__hmShownToastIds.has(tid)) return;
            win.__hmShownToastIds.add(tid);

            let stack = doc.getElementById('hm-toast-portal');
            if (!stack) {{
              stack = doc.createElement('div');
              stack.id = 'hm-toast-portal';
              stack.className = 'ds-toast-stack';
              doc.body.appendChild(stack);
            }}

            const kind = item.getAttribute('data-toast-kind') || 'info';
            const title = item.getAttribute('data-toast-title') || '';
            const msg = item.getAttribute('data-toast-msg') || '';

            const toast = doc.createElement('div');
            toast.className = `ds-toast ds-toast-${{kind}}`;
            toast.setAttribute('data-toast-id', tid);
            toast.setAttribute('role', 'status');
            toast.setAttribute('aria-live', 'polite');

            const icoWrap = doc.createElement('span');
            if (item.firstElementChild) {{
              icoWrap.appendChild(item.firstElementChild.cloneNode(true));
            }}
            const body = doc.createElement('div');
            body.className = 'ds-toast-body';
            const titleEl = doc.createElement('div');
            titleEl.className = 'ds-toast-title';
            titleEl.textContent = title;
            const msgEl = doc.createElement('div');
            msgEl.className = 'ds-toast-msg';
            msgEl.textContent = msg;
            body.appendChild(titleEl);
            body.appendChild(msgEl);

            const closeBtn = doc.createElement('button');
            closeBtn.type = 'button';
            closeBtn.className = 'ds-toast-close';
            closeBtn.setAttribute('aria-label', 'Dismiss notification');
            const ns = 'http://www.w3.org/2000/svg';
            const xSvg = doc.createElementNS(ns, 'svg');
            xSvg.setAttribute('width', '14');
            xSvg.setAttribute('height', '14');
            xSvg.setAttribute('viewBox', '0 0 24 24');
            xSvg.setAttribute('fill', 'none');
            xSvg.setAttribute('stroke', 'currentColor');
            xSvg.setAttribute('stroke-width', '1.5');
            xSvg.setAttribute('stroke-linecap', 'round');
            xSvg.setAttribute('stroke-linejoin', 'round');
            xSvg.setAttribute('aria-hidden', 'true');
            const xPath = doc.createElementNS(ns, 'path');
            xPath.setAttribute('d', 'M18 6L6 18M6 6l12 12');
            xSvg.appendChild(xPath);
            closeBtn.appendChild(xSvg);

            toast.appendChild(icoWrap);
            toast.appendChild(body);
            toast.appendChild(closeBtn);
            stack.appendChild(toast);

            let timer = null;
            const dismiss = () => {{
              if (toast.dataset.dismissing) return;
              toast.dataset.dismissing = '1';
              win.clearTimeout(timer);
              toast.style.opacity = '0';
              toast.style.transform = 'translateY(8px) scale(0.97)';
              win.setTimeout(() => {{
                toast.remove();
                if (stack && stack.children.length === 0) stack.remove();
              }}, 200);
            }};
            closeBtn.addEventListener('click', dismiss);
            timer = win.setTimeout(dismiss, 4200);
            const pause = () => {{ win.clearTimeout(timer); }};
            const resume = () => {{
              win.clearTimeout(timer);
              timer = win.setTimeout(dismiss, 2200);
            }};
            toast.addEventListener('pointerenter', pause);
            toast.addEventListener('pointerleave', resume);
            toast.addEventListener('focusin', pause);
            toast.addEventListener('focusout', resume);
          }});
        }};

        // Avatar Fan-out (#5) — Escape collapses focused avatar stack
        const onAvatarKey = (e) => {{
          if (e.key === 'Escape' && e.target && e.target.classList && e.target.classList.contains('ds-avatar')) {{
            e.target.blur();
          }}
        }};
        doc.addEventListener('keydown', onAvatarKey);
        addCleanup(() => doc.removeEventListener('keydown', onAvatarKey));

        // Magnetic Button (#12) & Toggle Squash (#10) coordination
        const clearTransform = (el) => {{
          const btn = el && el.closest ? el.closest('button') : null;
          if (btn) btn.style.transform = '';
        }};
        const onAnyPointerDown = (e) => clearTransform(e.target);
        const onAnyPointerUp = (e) => clearTransform(e.target);
        doc.addEventListener('pointerdown', onAnyPointerDown, true);
        doc.addEventListener('pointerup', onAnyPointerUp, true);
        doc.addEventListener('pointercancel', onAnyPointerUp, true);
        addCleanup(() => {{
          doc.removeEventListener('pointerdown', onAnyPointerDown, true);
          doc.removeEventListener('pointerup', onAnyPointerUp, true);
          doc.removeEventListener('pointercancel', onAnyPointerUp, true);
        }});

        if (finePointer && !prefersReduced) {{
          const onMove = (e) => {{
            const btn = e.target && e.target.closest ? e.target.closest('button[kind="primary"], [data-testid="stBaseButton-primary"]') : null;
            if (!btn || btn.disabled || btn.matches(':active')) return;
            const r = btn.getBoundingClientRect();
            const dx = ((e.clientX - (r.left + r.width / 2)) / (r.width / 2)) * 3.5;
            const dy = ((e.clientY - (r.top + r.height / 2)) / (r.height / 2)) * 2.5;
            btn.style.transform = `translate(${{dx.toFixed(1)}}px, ${{dy.toFixed(1)}}px)`;
          }};
          const onOut = (e) => clearTransform(e.target);
          doc.addEventListener('pointermove', onMove, {{ passive: true }});
          doc.addEventListener('pointerout', onOut, {{ passive: true }});
          addCleanup(() => {{
            doc.removeEventListener('pointermove', onMove);
            doc.removeEventListener('pointerout', onOut);
          }});
        }}

        // Button to Progress (#15) — transient busy state until rerun completes
        doc.querySelectorAll('button[data-hm-busy="true"]').forEach(b => b.removeAttribute('data-hm-busy'));
        const onBusyClick = (e) => {{
          const btn = e.target && e.target.closest
            ? e.target.closest('[data-testid="stMain"] button[kind="primary"], [data-testid="stMain"] [data-testid="stBaseButton-primary"]')
            : null;
          if (!btn || btn.disabled) return;
          btn.setAttribute('data-hm-busy', 'true');
        }};
        doc.addEventListener('click', onBusyClick);
        addCleanup(() => doc.removeEventListener('click', onBusyClick));

        // Origin-Aware Menu (#16) — adapt transform-origin for portal popovers
        const portal = doc.getElementById('stFloatingOverlayPortal');
        const setMenuOrigins = () => {{
          const els = doc.querySelectorAll(
            '[data-testid="stPopoverBody"], [data-testid="stSelectboxVirtualDropdown"], [data-testid="stMultiSelectDropdown"]'
          );
          els.forEach((el) => {{
            const rect = el.getBoundingClientRect();
            const openUp = rect.bottom >= win.innerHeight - 12 && rect.top > win.innerHeight * 0.35;
            el.style.setProperty('--hm-menu-origin', openUp ? 'bottom center' : 'top center');
            el.style.setProperty('--hm-menu-y', openUp ? '4px' : '-4px');
          }});
        }};
        setMenuOrigins();
        if (portal && win.MutationObserver) {{
          const pmo = new win.MutationObserver(setMenuOrigins);
          pmo.observe(portal, {{ childList: true, subtree: true }});
          addCleanup(() => pmo.disconnect());
        }}

        // Run immediately and watch for streamed Streamlit nodes arriving after apply_theme()
        enhanceDom();
        const rootNode = doc.getElementById('root') || doc.body;
        if (rootNode && win.MutationObserver) {{
          let rafPending = false;
          const domMo = new win.MutationObserver((mutations) => {{
            if (rafPending) return;
            const relevant = mutations.some((m) => {{
              const tgt = m.target;
              if (tgt && tgt.nodeType === 1) {{
                if (tgt.matches && (tgt.matches('[data-ds-decode="true"]') || tgt.matches('.ds-tab-glide'))) return false;
              }}
              return m.addedNodes && m.addedNodes.length > 0 && Array.from(m.addedNodes).some((n) => {{
                return !(n.nodeType === 1 && n.classList && n.classList.contains('ds-tab-glide'));
              }});
            }});
            if (!relevant) return;
            rafPending = true;
            const raf = win.requestAnimationFrame(() => {{
              rafPending = false;
              enhanceDom();
            }});
            addCleanup(() => win.cancelAnimationFrame(raf));
          }});
          domMo.observe(rootNode, {{ childList: true, subtree: true }});
          addCleanup(() => domMo.disconnect());
        }}
      }} catch (_) {{}}
    }})();
    </script>
    """
    st.html(f'<span class="ds-enhancer-marker" data-seq="{render_seq}"></span>{js}', unsafe_allow_javascript=True)


# ---------------------------------------------------------------------------
# App Shell, Theme Toggle & Wipe Overlay
# ---------------------------------------------------------------------------
def render_wipe_overlay() -> None:
    """Backwards-compatible no-op; wipe overlay is mounted directly on document.body via JS."""
    return None


def render_theme_toggle() -> None:
    """Compact 3-option sidebar theme control (Light | Dark | System)."""
    mode = get_theme_mode()
    active_icon = {"light": "sun", "dark": "moon", "system": "monitor"}[mode]
    with st.sidebar:
        _render(
            f'<div class="ds-theme-label">'
            f'<span>APPEARANCE</span>'
            f'<span class="ds-theme-active-icon ds-icon-swap">{icon(active_icon, 14)}</span>'
            f'</div>'
        )
        c1, c2, c3 = st.columns(3)
        for col, target, label in (
            (c1, "light", "Light"),
            (c2, "dark", "Dark"),
            (c3, "system", "System"),
        ):
            with col:
                if st.button(
                    label,
                    key=f"hm_theme_btn_{target}",
                    type="primary" if mode == target else "secondary",
                    width="stretch",
                ):
                    _set_theme_mode(target)
                    st.rerun()


def demo_mode_banner() -> None:
    """Display a prominent privacy notice when Public Demo Mode is active."""
    _render(
        '<div class="ds-notice" role="note" aria-label="Public demo privacy notice">'
        '<div class="ds-notice-title">PUBLIC DEMO MODE · SYNTHETIC DATA &amp; SESSION-ONLY UPLOADS</div>'
        '<div>Do <strong>not</strong> upload real personal resumes or confidential information. '
        'Contact fields are masked, and anything you upload stays temporarily in your browser session only '
        '— it is never written to the shared database or visible to other visitors.</div>'
        '</div>'
    )


def apply_theme() -> None:
    """Inject active light/dark/system CSS, sidebar brand mark, theme toggle, and JS enhancers."""
    mode = get_theme_mode()
    st.markdown(_build_css(mode), unsafe_allow_html=True)
    with st.sidebar:
        _render(
            f"""
            <div class="ds-brand">
                <span class="ds-brand-mark">{icon("logo", 20)}</span>
                <div class="ds-brand-text">
                    <div class="ds-brand-row">
                        <span class="ds-brand-name">HireMatch</span>
                        <span class="ds-brand-pill">AI</span>
                    </div>
                    <span class="ds-brand-sub">{"public demo" if is_demo_mode() else "local recruitment"}</span>
                </div>
            </div>
            """
        )
    render_theme_toggle()
    if is_demo_mode():
        demo_mode_banner()
    mount_interactions()


def sidebar_footer() -> None:
    """Compact privacy & local-engine status card pinned in the sidebar."""
    if is_demo_mode():
        storage_line = "STORAGE · SESSION-ONLY DEMO"
        note = (
            "Synthetic profiles only. Emails and phones are masked, and visitor uploads "
            "expire with this browser session."
        )
    else:
        storage_line = "STORAGE · SQLITE ON-DEVICE"
        note = "Parsing, embeddings, and candidate data stay strictly on this machine."
    with st.sidebar:
        _render(
            f"""
            <div class="ds-side-footer">
                <div class="ds-status-line">
                    <span class="ds-status-dot"></span>
                    <span>LOCAL · MINILM-L6-V2</span>
                </div>
                <div class="ds-status-line">
                    <span class="ds-status-dot"></span>
                    <span>{storage_line}</span>
                </div>
                <div class="ds-side-note">
                    {note}
                </div>
            </div>
            """
        )


# ---------------------------------------------------------------------------
# Toast Stack (#6)
# ---------------------------------------------------------------------------
def push_toast(message: str, kind: str = "success", title: str = "") -> None:
    """Queue a real notification with a unique ID for the layered bottom-right Toast Stack."""
    seq = int(st.session_state.get("hm_toast_seq", 0)) + 1
    st.session_state["hm_toast_seq"] = seq
    queue = list(st.session_state.get("hm_toasts", []))
    queue.append({"id": seq, "message": message, "kind": kind, "title": title or kind.upper()})
    st.session_state["hm_toasts"] = queue[-3:]


def render_toasts() -> None:
    """Emit queued toasts into a hidden queue node for the body-owned toast portal."""
    queue = st.session_state.pop("hm_toasts", [])
    if not queue:
        return
    items = []
    for t in queue:
        kind = t.get("kind", "info")
        tid = t.get("id", "")
        ico = {"success": "check", "warning": "alert", "error": "alert"}.get(kind, "info")
        items.append(
            f'<div class="ds-toast-item" data-toast-id="{escape(str(tid))}" '
            f'data-toast-kind="{escape(kind)}" data-toast-title="{escape(t.get("title", ""))}" '
            f'data-toast-msg="{escape(t.get("message", ""))}">{icon(ico, 16)}</div>'
        )
    _render(f'<div class="ds-toast-queue" style="display:none;" aria-hidden="true">{"".join(items)}</div>')


# ---------------------------------------------------------------------------
# Headers, Sections & Step Indicator
# ---------------------------------------------------------------------------
def hero(title: str, subtitle: str, eyebrow: str = "LOCAL RECRUITMENT PLATFORM") -> None:
    """Landing hero with hero-scale mesh gradient and Text Decode eyebrow (app.py only)."""
    safe_eyebrow = escape(eyebrow)
    _render(
        f"""
        <div class="ds-hero ds-reveal">
            <div class="ds-hero-inner">
                <div class="ds-eyebrow">
                    <span class="ds-eyebrow-dot"></span>
                    <span data-ds-decode="true" aria-label="{safe_eyebrow}">{safe_eyebrow}</span>
                </div>
                <h1>{escape(title)}</h1>
                <p>{escape(subtitle)}</p>
            </div>
        </div>
        """
    )


def page_header(title: str, subtitle: str, eyebrow: str = "HIREMATCH AI") -> None:
    """Compact sub-page header with restrained Text Decode eyebrow."""
    safe_eyebrow = escape(eyebrow)
    _render(
        f"""
        <div class="ds-page-header ds-reveal">
            <div class="ds-page-eyebrow" data-ds-decode="true" aria-label="{safe_eyebrow}">{safe_eyebrow}</div>
            <h1 class="ds-page-title">{escape(title)}</h1>
            <p class="ds-page-subtitle">{escape(subtitle)}</p>
        </div>
        """
    )


def section(title: str, meta: str = "") -> None:
    """Sentence-case section heading with bottom hairline and optional mono metadata."""
    meta_html = f'<span class="ds-section-meta">{escape(meta)}</span>' if meta else ""
    _render(
        f"""
        <div class="ds-section">
            <div class="ds-section-title">{escape(title)}</div>
            {meta_html}
        </div>
        """
    )


def step_indicator(steps: list[str], active_index: int) -> None:
    """Pure HTML/CSS horizontal step bar."""
    parts = []
    for idx, label in enumerate(steps):
        if idx > 0:
            parts.append('<span class="ds-step-sep" aria-hidden="true"></span>')
        if idx < active_index:
            cls = "ds-step ds-step-done"
        elif idx == active_index:
            cls = "ds-step ds-step-active"
        else:
            cls = "ds-step"
        parts.append(
            f'<div class="{cls}">'
            f'<span class="ds-step-num">{idx + 1:02d}</span>'
            f'<span>{escape(label)}</span>'
            f'</div>'
        )
    _render(f'<div class="ds-steps" role="list">{"".join(parts)}</div>')


# ---------------------------------------------------------------------------
# Number Odometer (#2), Metric Cards & Progress Bar
# ---------------------------------------------------------------------------
def odometer_html(value: Any, key: str | None = None) -> str:
    """Render numeric strings with JS-transitioned rolling digit columns."""
    text = str(value)
    if not re.search(r"\d", text) or len(text) > 12:
        return escape(text)
    key_attr = f' data-odo-key="{escape(key)}"' if key else ""
    parts = []
    for ch in text:
        if ch.isdigit():
            digits = "".join(f"<span>{d}</span>" for d in range(10))
            parts.append(
                f'<span class="ds-odo-col">'
                f'<span class="ds-odo-strip" data-odo-digit="{ch}" style="--odo-digit: {ch};">{digits}</span>'
                f'</span>'
            )
        else:
            parts.append(f'<span class="ds-odo-static">{escape(ch)}</span>')
    return f'<span class="ds-odo"{key_attr} aria-label="{escape(text)}">{"".join(parts)}</span>'


def score_tier(score: float) -> tuple[str, str]:
    """Return (label, css_class) for a 0-100 match score."""
    if score >= 70:
        return "Strong match", "ds-badge-high"
    if score >= 40:
        return "Moderate", "ds-badge-mid"
    return "Low match", "ds-badge-low"


def badge(text: str, css_class: str = "ds-badge-info") -> str:
    """Return escaped HTML pill badge."""
    return f'<span class="ds-badge {css_class}">{escape(text)}</span>'


def score_badge(score: float) -> str:
    """Return HTML semantic tier badge for a match score."""
    label, css_class = score_tier(score)
    return badge(label, css_class)


def _card_html(card: dict, stagger_idx: int) -> str:
    raw_variant = card.get("variant", "")
    variant_cls = "ds-featured" if raw_variant == "featured" else ("ds-meta" if raw_variant == "meta" else "")
    delay_cls = f"ds-stagger-{min(stagger_idx, 4)}"
    label = str(card.get("label", ""))
    raw_val = card.get("value", "")
    if raw_variant != "meta" and re.fullmatch(r"[\d.,]+", str(raw_val).strip()):
        odo_key = f"{re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-')}-{stagger_idx}"
        val_html = odometer_html(raw_val, key=odo_key)
    else:
        val_html = escape(str(raw_val))
    suffix = card.get("suffix")
    suffix_html = f" <small>{escape(suffix)}</small>" if suffix else ""
    caption_html_val = card.get("caption_html", "")
    caption_text = card.get("caption", "")
    if caption_html_val:
        caption_block = f'<div class="ds-card-caption">{caption_html_val}</div>'
    elif caption_text:
        caption_block = f'<div class="ds-card-caption">{escape(str(caption_text))}</div>'
    else:
        caption_block = ""
    return (
        f'<div class="ds-card {variant_cls} ds-reveal {delay_cls}">'
        f'<div class="ds-card-label">{escape(label)}</div>'
        f'<div class="ds-card-value">{val_html}{suffix_html}</div>'
        f'{caption_block}</div>'
    )


def metric_cards(cards: Iterable[dict]) -> None:
    """Render a responsive row of stacked-shadow metric cards."""
    inner = "".join(_card_html(card, idx) for idx, card in enumerate(cards, 1))
    _render(f'<div class="ds-grid">{inner}</div>')


def progress_bar(score: float, label: str = "Match score") -> None:
    """Crisp 6px semantic progress bar with smooth width transition."""
    tokens = get_theme_tokens()
    clamped = min(max(float(score), 0.0), 100.0)
    fill_color = tokens["link"] if clamped >= 70 else (tokens["warning"] if clamped >= 40 else tokens["error"])
    head_html = (
        f'<div class="ds-progress-head">'
        f'<span>{escape(label)}</span>'
        f'<span>{clamped:.1f} / 100</span>'
        f'</div>'
        if label
        else ""
    )
    _render(
        f'<div class="ds-progress-wrap">'
        f'{head_html}'
        f'<div class="ds-progress-track">'
        f'<div class="ds-progress-fill" style="width: {clamped:.2f}%; background: {fill_color};"></div>'
        f'</div></div>'
    )


# ---------------------------------------------------------------------------
# Checkmark Draw (#8) & Pulse to Confirm (Principle 1)
# ---------------------------------------------------------------------------
def success_banner(message: str, detail: str = "") -> None:
    """Animated circular progress-to-checkmark success confirmation (replays every op)."""
    op_nonce = int(st.session_state.get("hm_op_nonce", 0)) + 1
    st.session_state["hm_op_nonce"] = op_nonce
    detail_html = f'<div class="ds-success-detail">{escape(detail)}</div>' if detail else ""
    _render(
        f'<div class="ds-success-banner" data-op-nonce="{op_nonce}" role="status" aria-live="polite">'
        f'<svg class="ds-check-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f'<circle class="ds-check-circle" cx="12" cy="12" r="10"/>'
        f'<path class="ds-check-mark" d="M8 12.5l2.8 2.8L16.5 9.5"/>'
        f'</svg>'
        f'<div><div class="ds-success-msg">{escape(message)}</div>{detail_html}</div>'
        f'</div>'
    )


# ---------------------------------------------------------------------------
# Avatar Fan-out (#5) — Real Candidate Monogram Stack
# ---------------------------------------------------------------------------
def _initials(name: str) -> str:
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def avatar_fanout(candidates: list[dict], max_visible: int = 6, label: str = "Active pool") -> None:
    """Overlapping candidate monogram stack that fans out smoothly on hover/focus."""
    if not candidates:
        return
    visible = candidates[:max_visible]
    overflow = len(candidates) - len(visible)
    avatars = []
    names_for_a11y = []
    for c in visible:
        name = c.get("name") or c.get("candidate_name") or "Candidate"
        names_for_a11y.append(name)
        skill_count = len(c.get("skills", []))
        tip = f"{name} ({skill_count} skills)" if skill_count else name
        avatars.append(
            f'<span class="ds-avatar" tabindex="0" title="{escape(tip)}" '
            f'aria-label="{escape(tip)}">{escape(_initials(name))}</span>'
        )
    if overflow > 0:
        avatars.append(f'<span class="ds-avatar ds-avatar-more" title="{overflow} more">+{overflow}</span>')
    summary = f"{len(candidates)} candidate{'s' if len(candidates) != 1 else ''} · hover to fan out"
    _render(
        f'<div class="ds-avatar-bar" role="group" aria-label="{escape(label)}: {escape(", ".join(names_for_a11y))}">'
        f'<div class="ds-avatar-group">{"".join(avatars)}</div>'
        f'<span class="ds-avatar-meta">{escape(label)} · {escape(summary)}</span>'
        f'</div>'
    )


# ---------------------------------------------------------------------------
# Skeleton Handoff (#14)
# ---------------------------------------------------------------------------
def skeleton_placeholder(slot: Any, layout: str = "cards") -> None:
    """Render layout-matched wireframe skeleton strictly while real work runs."""
    if layout == "charts":
        markup = (
            '<div class="ds-skel-grid">'
            '<div class="ds-skel-card" style="height:220px;"><div class="ds-skel-line" style="height:14px;width:45%;"></div>'
            '<div class="ds-skel-line" style="height:160px;width:100%;"></div></div>'
            '<div class="ds-skel-card" style="height:220px;"><div class="ds-skel-line" style="height:14px;width:40%;"></div>'
            '<div class="ds-skel-line" style="height:160px;width:100%;"></div></div>'
            '</div>'
        )
    elif layout == "comparison":
        markup = (
            '<div class="ds-comp-grid">'
            + "".join(
                '<div class="ds-skel-card" style="height:240px;">'
                '<div class="ds-skel-line" style="height:12px;width:30%;"></div>'
                '<div class="ds-skel-line" style="height:22px;width:70%;"></div>'
                '<div class="ds-skel-line" style="height:36px;width:55%;"></div>'
                '<div class="ds-skel-line" style="height:6px;width:100%;"></div>'
                '<div class="ds-skel-line" style="height:14px;width:90%;"></div>'
                '<div class="ds-skel-line" style="height:14px;width:85%;"></div>'
                '</div>'
                for _ in range(3)
            )
            + '</div>'
        )
    else:
        markup = (
            '<div class="ds-skel-grid">'
            + "".join(
                '<div class="ds-skel-card">'
                '<div class="ds-skel-line" style="height:12px;width:60%;"></div>'
                '<div class="ds-skel-line" style="height:28px;width:45%;"></div>'
                '<div class="ds-skel-line" style="height:12px;width:75%;"></div>'
                '</div>'
                for _ in range(4)
            )
            + '</div>'
        )
    compact = " ".join(line.strip() for line in markup.splitlines() if line.strip())
    slot.markdown(compact, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Skill Chips, Skill Card, Panels, Notices & Empty States
# ---------------------------------------------------------------------------
def skill_chips(skills: Iterable[str], kind: str = "neutral", empty_text: str = "None") -> None:
    """Render skills as semantic pills."""
    items = [s for s in skills if s]
    if not items:
        _render(f'<div class="ds-empty-inline">{escape(empty_text)}</div>')
        return
    dot_cls = {"match": "ds-dot-match", "miss": "ds-dot-miss", "preferred": "ds-dot-pref"}.get(kind)
    dot_html = f'<span class="ds-dot {dot_cls}"></span>' if dot_cls else ""
    chips = "".join(
        f'<span class="ds-chip ds-chip-{escape(kind)}">{dot_html}{escape(s)}</span>'
        for s in items
    )
    _render(f'<div class="ds-chips">{chips}</div>')


def skill_card(
    title: str,
    matched: list[str],
    missing: list[str],
    matched_kind: str = "match",
    empty_matched: str = "None matched.",
    empty_missing: str = "None missing.",
) -> None:
    """Bordered card displaying matched and missing skills with mono counts."""
    total = len(matched) + len(missing)
    meta = f"{len(matched)}/{total} matched" if total else "0 listed"
    m_dot = "ds-dot-pref" if matched_kind == "preferred" else "ds-dot-match"
    m_chips = (
        "".join(
            f'<span class="ds-chip ds-chip-{escape(matched_kind)}">'
            f'<span class="ds-dot {m_dot}"></span>{escape(s)}</span>'
            for s in matched
        )
        if matched
        else f'<div class="ds-empty-inline">{escape(empty_matched)}</div>'
    )
    x_chips = (
        "".join(
            f'<span class="ds-chip ds-chip-miss">'
            f'<span class="ds-dot ds-dot-miss"></span>{escape(s)}</span>'
            for s in missing
        )
        if missing
        else f'<div class="ds-empty-inline">{escape(empty_missing)}</div>'
    )
    _render(
        f'<div class="ds-skill-card ds-reveal">'
        f'<div class="ds-skill-card-head">'
        f'<span>{escape(title)}</span>'
        f'<span class="ds-section-meta">{escape(meta)}</span>'
        f'</div>'
        f'<div class="ds-skill-sublabel"><span>Matched</span><span>{len(matched)}</span></div>'
        f'<div class="ds-chips">{m_chips}</div>'
        f'<div class="ds-skill-sublabel"><span>Missing</span><span>{len(missing)}</span></div>'
        f'<div class="ds-chips">{x_chips}</div>'
        f'</div>'
    )


def panel(text: str, title: str = "Recruiter summary") -> None:
    """Clean summary panel with inset hairline and 2px ink left accent."""
    _render(
        f'<div class="ds-panel ds-reveal">'
        f'<div class="ds-panel-title">{escape(title)}</div>'
        f'<div>{escape(text)}</div>'
        f'</div>'
    )


def ai_notice(text: str, title: str = "Responsible AI · Decision support") -> None:
    """Soft-amber Responsible AI notice using DESIGN.md warning tokens."""
    _render(
        f'<div class="ds-notice">'
        f'<div class="ds-notice-title">{escape(title)}</div>'
        f'<div>{escape(text)}</div>'
        f'</div>'
    )


def empty_state(title: str, description: str) -> None:
    """Dashed-border empty state frame (ex-empty-state-card)."""
    _render(
        f'<div class="ds-empty-state ds-reveal">'
        f'<div class="ds-empty-title">{escape(title)}</div>'
        f'<div class="ds-empty-desc">{escape(description)}</div>'
        f'</div>'
    )


# ---------------------------------------------------------------------------
# Comparison Grid & Skill Matrix Table (Page 5)
# ---------------------------------------------------------------------------
def _inline_chips_html(skills: list[str], kind: str, empty_text: str) -> str:
    if not skills:
        return f'<div class="ds-empty-inline">{escape(empty_text)}</div>'
    dot_cls = {"match": "ds-dot-match", "miss": "ds-dot-miss", "preferred": "ds-dot-pref"}.get(kind)
    dot_html = f'<span class="ds-dot {dot_cls}"></span>' if dot_cls else ""
    chips = "".join(
        f'<span class="ds-chip ds-chip-{escape(kind)}">{dot_html}{escape(s)}</span>'
        for s in skills
    )
    return f'<div class="ds-chips">{chips}</div>'


def comparison_cards(results: list[dict]) -> None:
    """Unified responsive CSS Grid for side-by-side candidate comparison cards."""
    tokens = get_theme_tokens()
    cards_html = []
    for idx, res in enumerate(results, 1):
        top_cls = "ds-comp-top" if idx == 1 else ""
        top_tag = badge("Top match", "ds-badge-info") if idx == 1 else ""
        score = float(res.get("final_match_score", 0.0))
        clamped = min(max(score, 0.0), 100.0)
        bar_color = tokens["link"] if clamped >= 70 else (tokens["warning"] if clamped >= 40 else tokens["error"])
        pref_val = (
            f"{res.get('preferred_skill_coverage', 0.0):.1f}%"
            if res.get("has_preferred_skills", True)
            else "n/a"
        )
        cand_name = res.get("candidate_name", "Candidate")
        odo_key = f"comp-{re.sub(r'[^a-z0-9]+', '-', cand_name.lower()).strip('-')}-{idx}"
        delay_cls = f"ds-stagger-{min(idx, 4)}"
        cards_html.append(
            f'<div class="ds-comp-card {top_cls} ds-reveal {delay_cls}">'
            f'<div class="ds-comp-rank-row">'
            f'<span class="ds-comp-rank">RANK #{idx:02d}</span>'
            f'{top_tag}'
            f'</div>'
            f'<div class="ds-comp-name" title="{escape(cand_name)}">'
            f'{escape(cand_name)}</div>'
            f'<div class="ds-comp-score-row">'
            f'<span class="ds-comp-score">{odometer_html(f"{score:.1f}", key=odo_key)} <small>/ 100</small></span>'
            f'{score_badge(score)}'
            f'</div>'
            f'<div class="ds-progress-track">'
            f'<div class="ds-progress-fill" style="width: {clamped:.2f}%; background: {bar_color};"></div>'
            f'</div>'
            f'<div class="ds-comp-metrics">'
            f'<div class="ds-comp-metric-row"><span>Semantic similarity</span>'
            f'<span>{res.get("semantic_similarity_score", 0.0):.1f}%</span></div>'
            f'<div class="ds-comp-metric-row"><span>Required skills</span>'
            f'<span>{res.get("required_skill_coverage", 0.0):.1f}%</span></div>'
            f'<div class="ds-comp-metric-row"><span>Preferred skills</span>'
            f'<span>{pref_val}</span></div>'
            f'</div>'
            f'<div class="ds-skill-sublabel"><span>Matched required</span>'
            f'<span>{len(res.get("matched_required_skills", []))}</span></div>'
            f'{_inline_chips_html(res.get("matched_required_skills", []), "match", "None")}'
            f'<div class="ds-skill-sublabel"><span>Missing required</span>'
            f'<span>{len(res.get("missing_required_skills", []))}</span></div>'
            f'{_inline_chips_html(res.get("missing_required_skills", []), "miss", "Full coverage")}'
            f'<div class="ds-skill-sublabel"><span>Matched preferred</span>'
            f'<span>{len(res.get("matched_preferred_skills", []))}</span></div>'
            f'{_inline_chips_html(res.get("matched_preferred_skills", []), "preferred", "None")}'
            f'<div class="ds-comp-note">{escape(res.get("explanation", ""))}</div>'
            f'</div>'
        )
    _render(f'<div class="ds-comp-grid">{"".join(cards_html)}</div>')


def skill_matrix_table(all_job_skills: list[tuple[str, str]], results: list[dict]) -> None:
    """Scrollable HTML skill-by-skill coverage matrix using ex-data-table-cell tokens."""
    if not all_job_skills or not results:
        return
    headers = ["<th>SKILL</th>", "<th>CATEGORY</th>"] + [
        f'<th>{escape(r.get("candidate_name", "Candidate"))}</th>' for r in results
    ]
    rows_html = []
    for skill, category in all_job_skills:
        cat_badge = (
            badge("Required", "ds-badge-neutral")
            if category == "Required"
            else badge("Preferred", "ds-badge-violet")
        )
        cells = [f'<td class="ds-table-skill">{escape(skill)}</td>', f"<td>{cat_badge}</td>"]
        for res in results:
            matched_all = {
                s.lower()
                for s in (res.get("matched_required_skills", []) + res.get("matched_preferred_skills", []))
            }
            if skill.lower() in matched_all:
                pill = '<span class="ds-badge ds-badge-high"><span class="ds-dot ds-dot-match"></span>Matched</span>'
            else:
                pill = '<span class="ds-badge ds-badge-low"><span class="ds-dot ds-dot-miss"></span>Missing</span>'
            cells.append(f"<td>{pill}</td>")
        rows_html.append(f'<tr>{"".join(cells)}</tr>')

    _render(
        f'<div class="ds-table-wrap ds-reveal">'
        f'<table class="ds-table">'
        f'<thead><tr>{"".join(headers)}</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        f'</table></div>'
    )
