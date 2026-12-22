"""Standalone shields-style SVG badge generator for RepoTax."""

from __future__ import annotations

import html


def format_token_count(tokens: int) -> str:
    if tokens >= 1_000_000:
        return f"{tokens / 1_000_000:.1f}M tok"
    if tokens >= 1_000:
        return f"{tokens / 1_000:.1f}k tok"
    return f"{tokens} tok"


def badge_color(tokens: int) -> str:
    if tokens <= 15_000:
        return "#34d399"  # emerald
    if tokens <= 50_000:
        return "#38bdf8"  # sky
    if tokens <= 120_000:
        return "#fbbf24"  # amber
    if tokens <= 250_000:
        return "#fb923c"  # orange
    return "#fb7185"      # rose


def render_badge_svg(tokens: int, label: str = "AI context tax", color: str | None = None) -> str:
    """Render a crisp, flat SVG badge with zero external font or network dependencies."""
    val_text = format_token_count(tokens)
    fill = color or badge_color(tokens)
    lbl_esc = html.escape(label)
    val_esc = html.escape(val_text)

    # Approximate text width for 11px DejaVu Sans / Verdana
    lw = max(58, int(len(label) * 6.5) + 16)
    rw = max(50, int(len(val_text) * 6.7) + 16)
    total = lw + rw

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="20" role="img" aria-label="{lbl_esc}: {val_esc}">
  <linearGradient id="s" x2="0" y2="100%">
    <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
    <stop offset="1" stop-opacity=".1"/>
  </linearGradient>
  <clipPath id="r">
    <rect width="{total}" height="20" rx="3" fill="#fff"/>
  </clipPath>
  <g clip-path="url(#r)">
    <rect width="{lw}" height="20" fill="#2d333b"/>
    <rect x="{lw}" width="{rw}" height="20" fill="{fill}"/>
    <rect width="{total}" height="20" fill="url(#s)"/>
  </g>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">
    <text x="{lw / 2:.1f}" y="14" fill="#010101" fill-opacity=".3">{lbl_esc}</text>
    <text x="{lw / 2:.1f}" y="13">{lbl_esc}</text>
    <text x="{lw + rw / 2:.1f}" y="14" fill="#010101" fill-opacity=".3">{val_esc}</text>
    <text x="{lw + rw / 2:.1f}" y="13" fill="#0b0f14" font-weight="600">{val_esc}</text>
  </g>
</svg>
"""
