"""Centralized design tokens, number formatting, WCAG contrast utilities, and Plotly template."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple
import plotly.graph_objects as go
import plotly.io as pio


@dataclass(frozen=True)
class ThemeTokens:
    """Single source of truth for the Obsidian-Lime CleanTech design system."""

    bg: str = "#0B0C0A"
    card: str = "#141613"
    card_elevated: str = "#1B1E19"
    border: str = "#23261F"
    border_hover: str = "#383D32"
    radius_px: int = 16

    accent_lime: str = "#B6F500"
    accent_lime_soft: str = "rgba(182, 245, 0, 0.15)"
    accent_lime_mid: str = "rgba(182, 245, 0, 0.32)"
    accent_emerald: str = "#34D399"
    accent_cyan: str = "#38BDF8"
    accent_amber: str = "#FACC15"

    bar_muted: str = "#2A2E26"
    bar_secondary: str = "#3D4337"
    gridline: str = "rgba(138, 144, 128, 0.13)"

    text_primary: str = "#F2F4EE"
    text_secondary: str = "#C5C9BC"
    text_muted: str = "#8A9080"

    negative: str = "#FF5A4F"
    negative_soft: str = "rgba(255, 90, 79, 0.16)"
    warning: str = "#FB923C"

    font_family: str = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"


TOKENS = ThemeTokens()
TEMPLATE_NAME = "solarguard_lime"


def register_plotly_template() -> str:
    """Register and return the custom SolarGuard Lime-on-Obsidian Plotly template."""
    pio.templates[TEMPLATE_NAME] = go.layout.Template(
        layout=go.Layout(
            font=dict(family=TOKENS.font_family, size=12, color=TOKENS.text_secondary),
            title=dict(
                font=dict(family=TOKENS.font_family, size=15, color=TOKENS.text_primary),
                x=0.0,
                xanchor="left",
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            colorway=[
                TOKENS.accent_lime,
                TOKENS.accent_cyan,
                TOKENS.accent_emerald,
                TOKENS.negative,
                TOKENS.accent_amber,
                TOKENS.text_muted,
            ],
            hoverlabel=dict(
                bgcolor="#141613",
                bordercolor=TOKENS.border_hover,
                font=dict(family=TOKENS.font_family, size=12, color=TOKENS.text_primary),
            ),
            xaxis=dict(
                showgrid=False,
                linecolor=TOKENS.border,
                tickfont=dict(size=11, color=TOKENS.text_muted),
                title=dict(font=dict(size=11.5, color=TOKENS.text_muted)),
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor=TOKENS.gridline,
                zeroline=True,
                zerolinecolor=TOKENS.border,
                tickfont=dict(size=11, color=TOKENS.text_muted),
                title=dict(font=dict(size=11.5, color=TOKENS.text_muted)),
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="left",
                x=0.0,
                bgcolor="rgba(20, 22, 19, 0.65)",
                bordercolor=TOKENS.border,
                borderwidth=1,
                font=dict(size=11.5, color=TOKENS.text_primary),
            ),
        )
    )
    return TEMPLATE_NAME


register_plotly_template()


def format_compact_number(value: float, decimals: int = 1) -> str:
    """Format numbers cleanly as 1,234 (<10k), 12.5k (>=10k), or 1.2M (>=1M)."""
    abs_v = abs(float(value))
    sign = "-" if float(value) < 0 else ""
    if abs_v >= 1_000_000.0:
        return f"{sign}{abs_v / 1_000_000.0:.{decimals}f}M"
    if abs_v >= 10_000.0:
        return f"{sign}{abs_v / 1_000.0:.{decimals}f}k"
    if abs_v >= 1_000.0:
        return f"{sign}{abs_v:,.0f}"
    if abs_v >= 100.0:
        return f"{sign}{abs_v:.{min(decimals, 1)}f}"
    return f"{sign}{abs_v:.{decimals}f}"


def format_energy_auto(kwh_value: float) -> Tuple[str, str]:
    """Return (formatted_number, scaled_unit) for kWh/MWh/GWh so units are always crisp."""
    abs_v = abs(float(kwh_value))
    if abs_v >= 1_000_000.0:
        return f"{kwh_value / 1_000_000.0:,.2f}", "GWh"
    if abs_v >= 10_000.0:
        return f"{kwh_value / 1_000.0:,.1f}", "MWh"
    return f"{kwh_value:,.0f}", "kWh"


def _relative_luminance(hex_color: str) -> float:
    """Compute WCAG 2.1 relative luminance for a 6-digit hex color."""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return 0.0
    channels = []
    for i in (0, 2, 4):
        c = int(h[i : i + 2], 16) / 255.0
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def wcag_contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    """Return WCAG 2.1 contrast ratio (1.0 to 21.0) between foreground and background hex colors."""
    l1 = _relative_luminance(fg_hex)
    l2 = _relative_luminance(bg_hex)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)
