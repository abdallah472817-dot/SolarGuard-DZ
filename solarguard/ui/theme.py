"""Obsidian-Lime (#0B0C0A / #141613 / #B6F500) UI theme, RTL support, and executive components."""

from __future__ import annotations

import html
from typing import TYPE_CHECKING, Any, Dict, List
import streamlit as st

from solarguard.config import WILAYAS_CATALOG, bi, wilaya_display_name
from solarguard.ui.tokens import TOKENS, format_compact_number

if TYPE_CHECKING:
    from solarguard.ui import AppContext


def _build_obsidian_lime_css() -> str:
    t = TOKENS
    return f"""
<style>
/* ==========================================================================
   1. CENTRAL DESIGN TOKENS (sourced from solarguard/ui/tokens.py)
   ========================================================================== */
:root {{
    --sg-bg: {t.bg};
    --sg-card: {t.card};
    --sg-card-elevated: {t.card_elevated};
    --sg-border: {t.border};
    --sg-border-hover: {t.border_hover};
    --sg-radius: {t.radius_px}px;
    --sg-lime: {t.accent_lime};
    --sg-lime-soft: {t.accent_lime_soft};
    --sg-lime-mid: {t.accent_lime_mid};
    --sg-text: {t.text_primary};
    --sg-text-sec: {t.text_secondary};
    --sg-muted: {t.text_muted};
    --sg-neg: {t.negative};
    --sg-neg-soft: {t.negative_soft};
}}

/* ==========================================================================
   2. VIEWPORT, INTER TYPOGRAPHY & STREAMLIT CHROME CLEANUP
   ========================================================================== */
html, body, [data-testid="stAppViewContainer"] {{
    background-color: var(--sg-bg) !important;
    color: var(--sg-text) !important;
    font-family: {t.font_family};
    overflow-x: hidden;
}}

[data-testid="stDecoration"],
[data-testid="stAppDeployButton"],
#MainMenu,
footer {{
    display: none !important;
    visibility: hidden !important;
}}

header[data-testid="stHeader"] {{
    background: transparent !important;
    height: 2.1rem !important;
    min-height: 2.1rem !important;
}}

.block-container {{
    padding-top: 0.85rem !important;
    padding-bottom: 1.8rem !important;
    padding-left: 1.65rem !important;
    padding-right: 1.65rem !important;
    max-width: 1520px !important;
}}

@media (max-width: 768px) {{
    .block-container {{
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
        padding-top: 0.65rem !important;
    }}
    .sg-banner {{
        padding: 13px 15px !important;
    }}
    .sg-banner-title {{
        font-size: 1.08rem !important;
    }}
}}

/* ==========================================================================
   3. HERO HEADER BANNER & STATUS PILLS
   ========================================================================== */
.sg-banner {{
    background:
        radial-gradient(circle at 92% 15%, rgba(182, 245, 0, 0.10) 0%, transparent 44%),
        linear-gradient(135deg, #141613 0%, #10120F 100%);
    color: var(--sg-text);
    border: 1px solid var(--sg-border);
    border-left: 4px solid var(--sg-lime);
    border-radius: var(--sg-radius);
    padding: 16px 22px;
    margin-bottom: 14px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
}}

.sg-banner-title {{
    font-size: 1.28rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: var(--sg-text);
    margin: 0;
    line-height: 1.25;
}}

.sg-banner-sub {{
    font-size: 0.83rem;
    color: var(--sg-muted);
    margin-top: 4px;
    line-height: 1.4;
}}

.sg-pill-row {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 7px;
}}

.sg-pill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #1B1E19;
    border: 1px solid var(--sg-border);
    color: var(--sg-text);
    border-radius: 999px;
    padding: 4px 11px;
    font-size: 0.75rem;
    font-weight: 600;
    white-space: nowrap;
}}

.sg-pill-lime {{
    background: var(--sg-lime-soft);
    border: 1px solid var(--sg-lime-mid);
    color: var(--sg-lime);
}}

.sg-pill-neg {{
    background: var(--sg-neg-soft);
    border: 1px solid rgba(255, 90, 79, 0.36);
    color: var(--sg-neg);
}}

.sg-dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--sg-lime);
    box-shadow: 0 0 8px rgba(182, 245, 0, 0.85);
    display: inline-block;
}}

/* ==========================================================================
   4. KPI METRIC CARDS — Large Bold Inter Numbers, Uppercase Labels & ▲/▼ Pills
   ========================================================================== */
[data-testid="stMetric"] {{
    background-color: var(--sg-card) !important;
    border: 1px solid var(--sg-border) !important;
    border-radius: var(--sg-radius) !important;
    padding: 15px 16px !important;
    transition: border-color 0.16s ease, transform 0.16s ease;
    height: 100%;
    overflow: visible !important;
}}

[data-testid="stMetric"]:hover {{
    border-color: var(--sg-border-hover) !important;
    transform: translateY(-1px);
}}

[data-testid="stMetricLabel"] {{
    overflow: visible !important;
    white-space: normal !important;
}}

[data-testid="stMetricLabel"] p,
[data-testid="stMetricLabel"] div {{
    font-size: 0.71rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--sg-muted) !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: unset !important;
    line-height: 1.25 !important;
}}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] > div {{
    font-size: clamp(1.18rem, 1.42vw, 1.62rem) !important;
    font-weight: 700 !important;
    color: var(--sg-text) !important;
    letter-spacing: -0.025em;
    font-variant-numeric: tabular-nums;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    word-break: keep-all;
    line-height: 1.18 !important;
    margin-top: 4px;
}}

/* Default neutral delta pill */
[data-testid="stMetricDelta"] {{
    display: inline-flex !important;
    align-items: center;
    width: fit-content;
    border-radius: 999px;
    padding: 2px 9px !important;
    margin-top: 6px;
    font-size: 0.72rem !important;
    font-weight: 650 !important;
    background: #1B1E19;
    border: 1px solid var(--sg-border);
    color: var(--sg-muted) !important;
    white-space: normal !important;
    overflow: visible !important;
}}

/* ▲ Lime Pill */
[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Up"]) {{
    background: var(--sg-lime-soft) !important;
    border: 1px solid var(--sg-lime-mid) !important;
    color: var(--sg-lime) !important;
}}

[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Up"]) div,
[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Up"]) svg {{
    color: var(--sg-lime) !important;
    fill: var(--sg-lime) !important;
}}

/* ▼ Negative Coral-Red Pill */
[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]) {{
    background: var(--sg-neg-soft) !important;
    border: 1px solid rgba(255, 90, 79, 0.36) !important;
    color: var(--sg-neg) !important;
}}

[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]) div,
[data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]) svg {{
    color: var(--sg-neg) !important;
    fill: var(--sg-neg) !important;
}}

/* ==========================================================================
   5. CARDS, SIGNAL LEDGER, AUTO-INSIGHT CARD & SECTION HEADERS
   ========================================================================== */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: var(--sg-card) !important;
    border: 1px solid var(--sg-border) !important;
    border-radius: var(--sg-radius) !important;
}}

.sg-section-hdr {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.96rem;
    font-weight: 650;
    color: var(--sg-text);
    margin: 0.1rem 0 0.25rem 0;
    letter-spacing: -0.01em;
    line-height: 1.3;
}}

.sg-section-hdr::before {{
    content: "";
    display: inline-block;
    width: 3px;
    height: 14px;
    border-radius: 3px;
    background: var(--sg-lime);
    flex-shrink: 0;
}}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {{
    color: var(--sg-muted) !important;
    font-size: 0.79rem !important;
}}

/* Signal Ledger */
.sg-ledger {{
    display: flex;
    flex-direction: column;
    gap: 9px;
    margin-top: 6px;
}}

.sg-ledger-row {{
    background: #10120F;
    border: 1px solid var(--sg-border);
    border-radius: 11px;
    padding: 8px 11px;
}}

.sg-ledger-top {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 5px;
}}

.sg-ledger-lbl {{
    font-size: 0.73rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--sg-muted);
}}

.sg-ledger-val {{
    font-size: 0.9rem;
    font-weight: 700;
    color: var(--sg-text);
    font-variant-numeric: tabular-nums;
}}

.sg-ledger-bar-bg {{
    width: 100%;
    height: 5px;
    background: #23261F;
    border-radius: 999px;
    overflow: hidden;
}}

.sg-ledger-bar-fill {{
    height: 100%;
    background: var(--sg-lime);
    border-radius: 999px;
}}

/* Auto-Generated Insight Card */
.sg-insight-list {{
    display: flex;
    flex-direction: column;
    gap: 9px;
    margin-top: 6px;
}}

.sg-insight-item {{
    background: #10120F;
    border: 1px solid var(--sg-border);
    border-left: 3px solid var(--sg-lime);
    border-radius: 12px;
    padding: 10px 13px;
}}

.sg-insight-item-alert {{
    border-left-color: var(--sg-neg);
}}

.sg-insight-tag {{
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: var(--sg-lime);
    margin-bottom: 3px;
}}

.sg-insight-tag-alert {{
    color: var(--sg-neg);
}}

.sg-insight-txt {{
    font-size: 0.82rem;
    color: var(--sg-text);
    line-height: 1.45;
}}

/* ==========================================================================
   6. SIDEBAR & CONTROLS
   ========================================================================== */
section[data-testid="stSidebar"] {{
    background-color: #0E100D !important;
    border-right: 1px solid var(--sg-border) !important;
}}

section[data-testid="stSidebar"] hr {{
    border-color: var(--sg-border) !important;
    margin: 0.7rem 0 !important;
}}

[data-testid="stSidebarNav"] {{
    padding-top: 0.55rem !important;
    padding-bottom: 0.35rem !important;
    border-bottom: 1px solid var(--sg-border);
}}

[data-testid="stSidebarNav"] a {{
    border-radius: 10px !important;
    padding: 0.44rem 0.75rem !important;
    margin: 1px 6px !important;
    color: var(--sg-text-sec) !important;
    font-weight: 500 !important;
    border-left: 3px solid transparent;
}}

[data-testid="stSidebarNav"] a:hover {{
    background-color: #1A1D18 !important;
    color: var(--sg-text) !important;
}}

[data-testid="stSidebarNav"] a[aria-current="page"] {{
    background: linear-gradient(90deg, rgba(182, 245, 0, 0.16) 0%, rgba(182, 245, 0, 0.03) 100%) !important;
    border-left: 3px solid var(--sg-lime) !important;
    color: var(--sg-text) !important;
    font-weight: 650 !important;
}}

[data-testid="stSidebarNav"] a[aria-current="page"] span {{
    color: var(--sg-lime) !important;
    font-weight: 650 !important;
}}

.sg-brand-card {{
    background: var(--sg-card);
    border: 1px solid var(--sg-border);
    border-radius: 14px;
    padding: 11px 13px;
    margin-bottom: 10px;
}}

.sg-brand-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}}

.sg-brand-title {{
    font-size: 1.04rem;
    font-weight: 700;
    color: var(--sg-text);
    letter-spacing: -0.01em;
}}

.sg-brand-badge {{
    font-size: 0.65rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #0B0C0A;
    background: var(--sg-lime);
    padding: 2px 8px;
    border-radius: 999px;
}}

.sg-brand-sub {{
    font-size: 0.74rem;
    color: var(--sg-muted);
    margin-top: 4px;
    line-height: 1.35;
}}

.sg-sb-section {{
    font-size: 0.69rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--sg-muted);
    margin: 0.35rem 0 0.3rem 0;
}}

.sg-sb-status {{
    background: #141613;
    border: 1px solid var(--sg-border);
    border-radius: 11px;
    padding: 8px 11px;
    margin-top: 8px;
    font-size: 0.75rem;
    color: var(--sg-text-sec);
    line-height: 1.4;
}}

[data-testid="stWidgetLabel"] p {{
    color: var(--sg-text-sec) !important;
    font-size: 0.79rem !important;
    font-weight: 500 !important;
}}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div,
div[data-baseweb="base-input"] {{
    background-color: #10120F !important;
    border-color: var(--sg-border) !important;
    border-radius: 10px !important;
    color: var(--sg-text) !important;
}}

div[data-baseweb="select"] > div:hover,
div[data-baseweb="input"] > div:hover {{
    border-color: var(--sg-lime) !important;
}}

div[data-baseweb="tab-list"] {{
    gap: 6px;
    background: #10120F;
    padding: 5px 6px;
    border-radius: 12px;
    border: 1px solid var(--sg-border);
    margin-bottom: 0.65rem;
}}

button[data-baseweb="tab"] {{
    border-radius: 9px !important;
    padding: 6px 15px !important;
    color: var(--sg-muted) !important;
    font-weight: 600 !important;
    border: none !important;
    background: transparent !important;
}}

button[data-baseweb="tab"][aria-selected="true"] {{
    background: var(--sg-lime-soft) !important;
    color: var(--sg-lime) !important;
    box-shadow: inset 0 0 0 1px var(--sg-lime-mid);
}}

div[data-baseweb="tab-highlight"] {{
    display: none !important;
}}

[data-testid="stDownloadButton"] button,
[data-testid="stButton"] button {{
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.81rem !important;
}}

[data-testid="stDownloadButton"] button[kind="primary"],
[data-testid="stButton"] button[kind="primary"] {{
    background: var(--sg-lime) !important;
    color: #0B0C0A !important;
    border: 1px solid var(--sg-lime) !important;
    font-weight: 700 !important;
}}

[data-testid="stDownloadButton"] button[kind="secondary"],
[data-testid="stButton"] button[kind="secondary"] {{
    background-color: #1A1D18 !important;
    color: var(--sg-text) !important;
    border: 1px solid var(--sg-border) !important;
}}

[data-testid="stDownloadButton"] button[kind="secondary"]:hover,
[data-testid="stButton"] button[kind="secondary"]:hover {{
    border-color: var(--sg-lime) !important;
    color: var(--sg-lime) !important;
}}

[data-testid="stDataFrame"] {{
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid var(--sg-border);
}}
</style>
"""


ARABIC_RTL_CSS = f"""
<style>
html, body, [data-testid="stAppViewContainer"], section[data-testid="stSidebar"] {{
    font-family: 'Noto Sans Arabic', 'IBM Plex Sans Arabic', 'Cairo', 'Tajawal',
                 'Segoe UI', Tahoma, sans-serif !important;
}}

.sg-banner {{
    direction: rtl;
    text-align: right;
    border-left: 1px solid {TOKENS.border} !important;
    border-right: 4px solid {TOKENS.accent_lime} !important;
}}

.sg-section-hdr,
.sg-brand-card,
.sg-sb-section,
.sg-sb-status,
.sg-insight-item,
.sg-ledger-row,
[data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"],
[data-testid="stAlert"],
[data-testid="stExpander"] summary {{
    direction: rtl;
    text-align: right;
    letter-spacing: 0 !important;
    text-transform: none !important;
}}

.sg-insight-item {{
    border-left: 1px solid {TOKENS.border} !important;
    border-right: 3px solid {TOKENS.accent_lime} !important;
}}

.sg-insight-item-alert {{
    border-right-color: {TOKENS.negative} !important;
}}

[data-testid="stMetric"] {{
    direction: rtl;
    text-align: right;
}}

[data-testid="stMetricLabel"] p,
[data-testid="stMetricLabel"] div {{
    text-transform: none !important;
    letter-spacing: 0 !important;
    font-size: 0.79rem !important;
    text-align: right !important;
}}

[data-testid="stMetricValue"] > div,
[data-testid="stMetricDelta"] > div,
.sg-ltr {{
    direction: ltr;
    unicode-bidi: isolate;
}}

[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"] {{
    direction: ltr;
}}

[data-testid="stSidebarNav"] a {{
    direction: rtl;
    text-align: right;
    border-left: none !important;
    border-right: 3px solid transparent;
}}

[data-testid="stSidebarNav"] a[aria-current="page"] {{
    background: linear-gradient(270deg, rgba(182, 245, 0, 0.16) 0%, rgba(182, 245, 0, 0.03) 100%) !important;
    border-left: none !important;
    border-right: 3px solid {TOKENS.accent_lime} !important;
}}
</style>
"""


def inject_custom_css(lang: str = "en") -> None:
    """Inject Obsidian-Lime theme CSS (plus RTL overrides when Arabic is active)."""
    st.markdown(_build_obsidian_lime_css(), unsafe_allow_html=True)
    if lang == "ar":
        st.markdown(ARABIC_RTL_CSS, unsafe_allow_html=True)


def inject_rtl_css() -> None:
    """Inject Arabic RTL stylesheet override when needed inside isolated view runs."""
    st.markdown(ARABIC_RTL_CSS, unsafe_allow_html=True)


def render_page_banner(ctx: "AppContext", page_title: str, subtitle: str) -> None:
    """Render top executive hero banner with Lime status pills and HTML escaping."""
    w = WILAYAS_CATALOG.get(ctx.wilaya_key, WILAYAS_CATALOG["Oran"])
    safe_title = html.escape(str(page_title))
    safe_sub = html.escape(str(subtitle))
    safe_site = html.escape(str(ctx.site_label))
    safe_wname = html.escape(str(wilaya_display_name(w, ctx.lang)))
    safe_curr = html.escape(str(ctx.tariff.currency))
    safe_sym = html.escape(str(ctx.tariff.symbol))
    yr_unit = bi(ctx.lang, "kWh/m²/yr", "kWh/m²/an", "kWh/m²/سنة")
    ess_lbl = bi(ctx.lang, "ESS", "BESS", "بطاريات")
    st.markdown(
        f"""
        <div class="sg-banner">
            <div>
                <div class="sg-banner-title">{safe_title}</div>
                <div class="sg-banner-sub">{safe_sub}</div>
            </div>
            <div class="sg-pill-row">
                <span class="sg-pill sg-pill-lime"><span class="sg-dot"></span>{safe_site}</span>
                <span class="sg-pill">☀️ {safe_wname} • <span class="sg-ltr">{w.annual_ghi_kwh_m2:.0f} {yr_unit}</span></span>
                <span class="sg-pill">⚡ <span class="sg-ltr">{ctx.pv_capacity_kwp:,.0f} kWp PV • {ctx.battery_capacity_kwh:,.0f} kWh</span> {ess_lbl}</span>
                <span class="sg-pill"><span class="sg-ltr">{safe_curr} ({safe_sym})</span></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str) -> None:
    """Render an HTML-escaped CleanTech section header with Lime accent rule."""
    st.markdown(f'<div class="sg-section-hdr">{html.escape(str(title))}</div>', unsafe_allow_html=True)


def render_sidebar_brand(subtitle: str, lang: str = "en") -> None:
    """Render sleek Obsidian-Lime brand card at the top of the sidebar."""
    safe_sub = html.escape(str(subtitle))
    badge_txt = "مباشر EMS" if lang == "ar" else "LIVE EMS"
    st.markdown(
        f"""
        <div class="sg-brand-card">
            <div class="sg-brand-row">
                <span class="sg-brand-title">⚡ SolarGuard-DZ</span>
                <span class="sg-brand-badge">{badge_txt}</span>
            </div>
            <div class="sg-brand-sub">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_signal_ledger(kpis: Dict[str, Any], lang: str = "en") -> None:
    """Render the structured Signal Ledger list (CF, Load Factor, Self-Consumption, PR, CO2)."""
    co2_str = format_compact_number(kpis["co2_avoided_tons"], 1)
    co2_bar = min(100.0, max(8.0, kpis["self_sufficiency_pct"]))
    entries = [
        (
            bi(lang, "Capacity Factor", "Facteur de Capacité", "معامل السعة (CF)"),
            f"{kpis['capacity_factor_pct']:.1f} %",
            min(100.0, kpis["capacity_factor_pct"] * 3.2),
        ),
        (
            bi(lang, "Load Factor", "Facteur de Charge", "معامل الحمل"),
            f"{kpis['load_factor_pct']:.1f} %",
            min(100.0, kpis["load_factor_pct"]),
        ),
        (
            bi(lang, "Self-Consumption", "Autoconsommation PV", "الاستهلاك الذاتي"),
            f"{kpis['self_consumption_pct']:.1f} %",
            min(100.0, kpis["self_consumption_pct"]),
        ),
        (
            bi(lang, "Performance Ratio (PR)", "Performance Ratio (PR)", "معامل الأداء (PR)"),
            f"{kpis['performance_ratio_pct']:.1f} %",
            min(100.0, kpis["performance_ratio_pct"]),
        ),
        (
            bi(lang, "CO₂ Avoided", "CO₂ Évité", "انبعاثات CO₂ المتجنبة"),
            f"{co2_str} tCO₂e",
            co2_bar,
        ),
    ]

    rows_html = ""
    for lbl, val, pct in entries:
        rows_html += (
            f'<div class="sg-ledger-row">'
            f'<div class="sg-ledger-top">'
            f'<span class="sg-ledger-lbl">{html.escape(lbl)}</span>'
            f'<span class="sg-ledger-val sg-ltr">{html.escape(val)}</span>'
            f"</div>"
            f'<div class="sg-ledger-bar-bg">'
            f'<div class="sg-ledger-bar-fill" style="width:{max(0.0, min(100.0, float(pct))):.1f}%;"></div>'
            f"</div>"
            f"</div>"
        )
    st.markdown(f'<div class="sg-ledger">{rows_html}</div>', unsafe_allow_html=True)


def render_insight_card(insights: List[Dict[str, str]]) -> None:
    """Render data-computed automated insight items with Lime & Coral accents."""
    items_html = ""
    for item in insights:
        is_alert = item.get("tone") == "alert"
        item_cls = "sg-insight-item sg-insight-item-alert" if is_alert else "sg-insight-item"
        tag_cls = "sg-insight-tag sg-insight-tag-alert" if is_alert else "sg-insight-tag"
        items_html += (
            f'<div class="{item_cls}">'
            f'<div class="{tag_cls}">{html.escape(item["tag"])}</div>'
            f'<div class="sg-insight-txt">{html.escape(item["text"])}</div>'
            f"</div>"
        )
    st.markdown(f'<div class="sg-insight-list">{items_html}</div>', unsafe_allow_html=True)


def render_heatmap_stat_pills(wh_stats: Dict[str, Any], lang: str = "en") -> None:
    """Render Peak Hour and After-18:00 Share badges above the Weekday x Hour heatmap."""
    pk_lbl = bi(lang, "Peak Window", "Créneau Pointe", "ساعة الذروة")
    ev_lbl = bi(lang, "After-18:00 Share", "Part après 18h00", "حصة ما بعد 18:00")
    day_lbl = bi(lang, "Daytime (08–18h)", "Journée (08–18h)", "حصة النهار (08–18)")
    st.markdown(
        f"""
        <div class="sg-pill-row" style="margin: 4px 0 6px 0;">
            <span class="sg-pill sg-pill-lime">⚡ {html.escape(pk_lbl)}: <span class="sg-ltr">{html.escape(wh_stats['peak_weekday'])} {html.escape(wh_stats['peak_cell_hour_label'])} ({wh_stats['peak_kw']:,.1f} kW)</span></span>
            <span class="sg-pill">🌙 {html.escape(ev_lbl)}: <span class="sg-ltr">{wh_stats['after_18_share_pct']:.1f}%</span></span>
            <span class="sg-pill">☀️ {html.escape(day_lbl)}: <span class="sg-ltr">{wh_stats['daytime_share_pct']:.1f}%</span></span>
        </div>
        """,
        unsafe_allow_html=True,
    )
