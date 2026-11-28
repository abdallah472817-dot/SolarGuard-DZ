"""Re-export centralized design tokens from solarguard.tokens for UI modules."""

from __future__ import annotations

from solarguard.tokens import (
    TEMPLATE_NAME,
    TOKENS,
    ThemeTokens,
    format_compact_number,
    format_energy_auto,
    register_plotly_template,
    wcag_contrast_ratio,
)

__all__ = [
    "TEMPLATE_NAME",
    "TOKENS",
    "ThemeTokens",
    "format_compact_number",
    "format_energy_auto",
    "register_plotly_template",
    "wcag_contrast_ratio",
]
