"""Unified Plotly 7 visualization suite reusing centralized Obsidian-Lime TOKENS."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from solarguard.config import PALETTE, WILAYAS_CATALOG, bi, wilaya_display_name, wilaya_zone_name
from solarguard.tokens import TEMPLATE_NAME, TOKENS, format_compact_number, format_energy_auto

HOVER_STYLE = dict(
    bgcolor=TOKENS.card,
    bordercolor=TOKENS.border_hover,
    font=dict(family=TOKENS.font_family, size=12, color=TOKENS.text_primary),
)


def _apply_solar_layout(
    fig: go.Figure,
    title: str = "",
    xaxis_title: str = "",
    yaxis_title: str = "",
    height: int = 390,
    hovermode: str = "x unified",
) -> go.Figure:
    """Apply centralized Obsidian-Lime Plotly template with transparent bg & minimal grid."""
    fig.update_layout(
        template=TEMPLATE_NAME,
        title=dict(
            text=title,
            font=dict(family=TOKENS.font_family, size=15, color=TOKENS.text_primary),
            x=0.0,
            xanchor="left",
        ),
        font=dict(family=TOKENS.font_family, size=12, color=TOKENS.text_secondary),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        hovermode=hovermode,
        hoverlabel=HOVER_STYLE,
        margin=dict(l=14, r=14, t=52 if title else 34, b=16),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(20, 22, 19, 0.55)",
            bordercolor=TOKENS.border,
            borderwidth=1,
            font=dict(size=11.5, color=TOKENS.text_primary),
        ),
    )
    fig.update_xaxes(
        title=dict(text=xaxis_title, font=dict(size=11.5, color=TOKENS.text_muted)),
        showgrid=False,
        linecolor=TOKENS.border,
        tickfont=dict(size=11, color=TOKENS.text_muted),
    )
    fig.update_yaxes(
        title=dict(text=yaxis_title, font=dict(size=11.5, color=TOKENS.text_muted)),
        showgrid=True,
        gridcolor=TOKENS.gridline,
        zeroline=True,
        zerolinecolor=TOKENS.border,
        tickfont=dict(size=11, color=TOKENS.text_muted),
    )
    return fig


def chart_highlighted_energy_bars(
    bar_stats: dict[str, Any],
    series_title: str = "Energy",
) -> go.Figure:
    """Reference bar chart: muted gray bars, max bar highlighted in Lime (#B6F500), and |z| > 3 markers."""
    bdf = bar_stats["bars_df"]
    unit = bar_stats["unit"]
    fig = go.Figure()

    if bdf.empty:
        return _apply_solar_layout(fig, yaxis_title=unit, height=380)

    # Downsample only if hourly > 600 bars while preserving max & anomaly rows
    if len(bdf) > 500:
        keep_mask = bdf["is_max"] | bdf["is_z_anomaly"]
        stride = max(len(bdf) // 300, 1)
        sampled_idx = sorted(set(bdf.index[::stride]).union(set(bdf.index[keep_mask])))
        plot_df = bdf.loc[sampled_idx].reset_index(drop=True)
    else:
        plot_df = bdf

    bar_colors = np.where(plot_df["is_max"], TOKENS.accent_lime, TOKENS.bar_muted)
    border_colors = np.where(plot_df["is_max"], TOKENS.accent_lime, "#34392F")

    custom = np.stack(
        [
            plot_df["pct_vs_prev"].to_numpy(),
            plot_df["pct_vs_mean"].to_numpy(),
            plot_df["z_score"].to_numpy(),
            plot_df["label"].to_numpy(),
        ],
        axis=-1,
    )

    fig.add_trace(
        go.Bar(
            x=plot_df["timestamp"],
            y=plot_df["value"],
            name=f"{series_title} ({unit})",
            marker=dict(color=bar_colors, line=dict(color=border_colors, width=0.8)),
            customdata=custom,
            hovertemplate=(
                "<b>%{customdata[3]}</b><br>"
                f"{series_title}: <b>%{{y:,.1f}} {unit}</b><br>"
                "vs Prior Step: <b>%{customdata[0]:+.1f}%</b><br>"
                "vs Period Mean: <b>%{customdata[1]:+.1f}%</b> (z = %{customdata[2]:+.2f})"
                "<extra></extra>"
            ),
        )
    )

    # Anomaly markers where |z-score| > 3
    anoms = plot_df.loc[plot_df["is_z_anomaly"]]
    if not anoms.empty:
        fig.add_trace(
            go.Scatter(
                x=anoms["timestamp"],
                y=anoms["value"] * 1.03,
                mode="markers",
                name="Outlier (|z| > 3)",
                marker=dict(
                    symbol="diamond",
                    size=9,
                    color=TOKENS.negative,
                    line=dict(color=TOKENS.bg, width=1.2),
                ),
                customdata=np.stack([anoms["z_score"], anoms["label"], anoms["value"]], axis=-1),
                hovertemplate=(
                    "<b>Outlier Flag (|z| > 3)</b><br>"
                    "%{customdata[1]}: <b>%{customdata[2]:,.1f} "
                    + unit
                    + "</b><br>z-score: <b>%{customdata[0]:+.2f}</b><extra></extra>"
                ),
            )
        )

    # Highlight annotation on maximum bar
    max_rows = plot_df.loc[plot_df["is_max"]]
    if not max_rows.empty:
        mr = max_rows.iloc[0]
        fig.add_annotation(
            x=mr["timestamp"],
            y=float(mr["value"]),
            text=f"<b>PEAK {format_compact_number(mr['value'], 1)} {unit}</b> ({mr['pct_vs_mean']:+.1f}%)",
            showarrow=True,
            arrowhead=2,
            arrowsize=0.9,
            arrowwidth=1.4,
            arrowcolor=TOKENS.accent_lime,
            ax=0,
            ay=-30,
            bgcolor="#141613",
            bordercolor=TOKENS.accent_lime,
            borderwidth=1,
            borderpad=4,
            font=dict(size=10.5, color=TOKENS.accent_lime, family=TOKENS.font_family),
        )

    max_y = max(float(plot_df["value"].max()), 1.0) * 1.22
    _apply_solar_layout(fig, yaxis_title=f"{series_title} ({unit})", height=390, hovermode="closest")
    fig.update_yaxes(range=[0, max_y])
    return fig


def chart_energy_breakdown_donut(kpis: dict[str, Any], lang: str = "en") -> go.Figure:
    """Supply breakdown ring donut with formatted Total Facility Demand + Unit in center."""
    direct_pv = max(float(kpis["direct_pv_kwh"]), 0.0)
    batt_dis = max(float(kpis["batt_to_load_kwh"]), 0.0)
    grid_imp = max(float(kpis["grid_import_kwh"]), 0.0)

    labels = [
        bi(lang, "Direct Solar PV", "PV Solaire Direct", "تغذية شمسية مباشرة"),
        bi(lang, "Battery ESS", "Batterie BESS", "تفريغ البطاريات"),
        bi(lang, "Grid Import", "Import Réseau", "استيراد الشبكة"),
    ]
    values = [direct_pv, batt_dis, grid_imp]
    if sum(values) <= 0:
        values = [0.0, 0.0, 1.0]

    colors = [TOKENS.accent_lime, TOKENS.accent_emerald, "#2D3329"]
    tot_num, tot_unit = format_energy_auto(kpis["total_load_kwh"])

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=np.round(values, 1),
                hole=0.70,
                sort=False,
                direction="clockwise",
                marker=dict(colors=colors, line=dict(color=TOKENS.card, width=2.5)),
                textinfo="percent",
                textposition="inside",
                textfont=dict(size=10.5, color=TOKENS.bg, family=TOKENS.font_family),
                hovertemplate="<b>%{label}</b><br>%{value:,.0f} kWh (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        template=TEMPLATE_NAME,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=HOVER_STYLE,
        height=235,
        margin=dict(l=6, r=6, t=8, b=28),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.02,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
            font=dict(size=10.5, color=TOKENS.text_secondary),
        ),
        annotations=[
            dict(
                text=(
                    f"<span style='font-size:10px;color:{TOKENS.text_muted};letter-spacing:0.06em;'>TOTAL DEMAND</span>"
                    f"<br><b style='font-size:18px;color:{TOKENS.text_primary};'>{tot_num}</b>"
                    f" <span style='font-size:11px;color:{TOKENS.accent_lime};'>{tot_unit}</span>"
                ),
                x=0.5,
                y=0.5,
                showarrow=False,
                align="center",
            )
        ],
    )
    return fig


def chart_weekday_hour_heatmap(wh_stats: dict[str, Any], unit: str = "kW") -> go.Figure:
    """Weekday (Mon-Sun) x Hour (00-23h) demand heatmap with 18:00 evening marker."""
    piv = wh_stats["pivot_df"]
    x_labels = [f"{int(h):02d}:00" for h in piv.columns]

    fig = go.Figure(
        data=go.Heatmap(
            z=np.round(piv.values, 1),
            x=x_labels,
            y=piv.index.tolist(),
            colorscale=[
                [0.0, "#10120F"],
                [0.35, "#222E15"],
                [0.70, "#65A30D"],
                [1.0, TOKENS.accent_lime],
            ],
            xgap=2,
            ygap=2,
            colorbar=dict(
                title=dict(text=f"Avg {unit}", font=dict(size=10.5, color=TOKENS.text_secondary)),
                tickfont=dict(size=10, color=TOKENS.text_muted),
                thickness=11,
                outlinewidth=0,
            ),
            hovertemplate="Day: <b>%{y}</b><br>Hour: <b>%{x}</b><br>Mean: <b>%{z:,.1f} "
            + unit
            + "</b><extra></extra>",
        )
    )
    # Vertical visual guide at 18:00 evening tariff transition
    fig.add_vline(x="18:00", line_width=1.3, line_dash="dash", line_color="rgba(242, 244, 238, 0.40)")
    _apply_solar_layout(
        fig,
        xaxis_title="Hour of Day (Dashed Line = 18:00 Evening Window)",
        yaxis_title="Weekday",
        height=330,
        hovermode="closest",
    )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def chart_scenario_comparison(scenarios_df: pd.DataFrame, currency_symbol: str) -> go.Figure:
    """Compare Grid-Only vs Solar PV Only vs Solar PV + Battery ESS."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    bar_cols = [TOKENS.bar_muted, TOKENS.accent_cyan, TOKENS.accent_lime]

    fig.add_trace(
        go.Bar(
            x=scenarios_df["Scenario"],
            y=scenarios_df["Period Bill"],
            name=f"Net Electricity Bill ({currency_symbol})",
            marker=dict(color=bar_cols[: len(scenarios_df)], line=dict(color=TOKENS.border, width=1)),
            text=[f"{format_compact_number(v, 1)} {currency_symbol}" for v in scenarios_df["Period Bill"]],
            textposition="outside",
            textfont=dict(size=11, color=TOKENS.text_primary),
            cliponaxis=False,
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=scenarios_df["Scenario"],
            y=scenarios_df["Self-Sufficiency (%)"],
            name="Self-Sufficiency (%)",
            mode="lines+markers+text",
            text=[f"{v:.1f}%" for v in scenarios_df["Self-Sufficiency (%)"]],
            textposition="top center",
            textfont=dict(size=11, color=TOKENS.accent_emerald),
            line=dict(color=TOKENS.accent_emerald, width=2.4),
            marker=dict(size=8, color=TOKENS.accent_emerald),
        ),
        secondary_y=True,
    )

    max_bill = max(float(scenarios_df["Period Bill"].max()), 1.0) * 1.24
    _apply_solar_layout(fig, height=340, hovermode="x unified")
    fig.update_yaxes(title_text=f"Period Bill ({currency_symbol})", range=[0, max_bill], secondary_y=False)
    fig.update_yaxes(title_text="Self-Sufficiency (%)", range=[0, 108], showgrid=False, secondary_y=True)
    return fig


def chart_energy_balance_timeline(df: pd.DataFrame, freq_key: str = "1D") -> go.Figure:
    """Multi-series energy balance & Battery SoC chart."""
    unit = "kW" if freq_key == "1h" else "kWh"
    plot_df = df.iloc[:: max(len(df) // 1200, 1)] if freq_key == "1h" and len(df) > 1400 else df

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.72, 0.28],
    )

    fig.add_trace(
        go.Scatter(
            x=plot_df["timestamp"],
            y=plot_df["pv_ac_kw"],
            name=f"Solar PV ({unit})",
            mode="lines",
            line=dict(color=PALETTE["pv"], width=2.2),
            fill="tozeroy",
            fillcolor=TOKENS.accent_lime_soft,
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=plot_df["timestamp"],
            y=plot_df["load_kw"],
            name=f"Facility Load ({unit})",
            mode="lines",
            line=dict(color=PALETTE["load"], width=2.0),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=plot_df["timestamp"],
            y=plot_df["grid_import_kw"],
            name=f"Grid Import ({unit})",
            mode="lines",
            line=dict(color=PALETTE["grid_import"], width=1.6, dash="dot"),
        ),
        row=1,
        col=1,
    )
    if "grid_export_kw" in plot_df.columns and float(plot_df["grid_export_kw"].max()) > 0.0:
        fig.add_trace(
            go.Scatter(
                x=plot_df["timestamp"],
                y=plot_df["grid_export_kw"],
                name=f"Grid Export ({unit})",
                mode="lines",
                line=dict(color=PALETTE["grid_export"], width=1.5, dash="dashdot"),
            ),
            row=1,
            col=1,
        )
    fig.add_trace(
        go.Scatter(
            x=plot_df["timestamp"],
            y=plot_df["battery_soc_pct"],
            name="Battery SoC (%)",
            mode="lines",
            line=dict(color=TOKENS.accent_emerald, width=1.9),
            fill="tozeroy",
            fillcolor="rgba(52, 211, 153, 0.14)",
        ),
        row=2,
        col=1,
    )

    _apply_solar_layout(fig, title="", height=410)
    fig.update_yaxes(title=dict(text=f"Power / Energy ({unit})"), row=1, col=1)
    fig.update_yaxes(title=dict(text="ESS SoC (%)"), range=[0, 105], row=2, col=1)
    return fig


def chart_energy_sankey(kpis: dict) -> go.Figure:
    """Sankey diagram tracing PV & Grid sources to Direct Load, Battery ESS, and Export."""
    direct_pv = max(kpis["direct_pv_kwh"], 0.0)
    pv_to_batt = max(kpis["pv_to_batt_kwh"], 0.0)
    grid_exp = max(kpis["grid_export_kwh"], 0.0)
    batt_to_ld = max(kpis["batt_to_load_kwh"], 0.0)
    grid_imp = max(kpis["grid_import_kwh"], 0.0)
    ess_loss = max(pv_to_batt - batt_to_ld, 0.0)

    labels = [
        "Solar PV Array",
        "Sonelgaz / Grid Supply",
        "Battery ESS",
        "Facility Load Consumed",
        "Grid Feed-In Export",
        "Storage Cycling Loss",
    ]
    node_colors = [
        TOKENS.accent_lime,
        TOKENS.negative,
        TOKENS.accent_emerald,
        TOKENS.accent_cyan,
        "#84CC16",
        TOKENS.text_muted,
    ]

    sources = [0, 0, 0, 2, 2, 1]
    targets = [3, 2, 4, 3, 5, 3]
    values = [direct_pv, pv_to_batt, grid_exp, batt_to_ld, ess_loss, grid_imp]
    link_colors = [
        "rgba(182, 245, 0, 0.38)",
        "rgba(52, 211, 153, 0.38)",
        "rgba(132, 204, 22, 0.36)",
        "rgba(56, 189, 248, 0.38)",
        "rgba(138, 144, 128, 0.30)",
        "rgba(255, 90, 79, 0.32)",
    ]

    triples = [(s, t, v, c) for s, t, v, c in zip(sources, targets, values, link_colors, strict=True) if v > 0.5]
    if not triples:
        triples = [(1, 3, max(kpis["total_load_kwh"], 1.0), "rgba(255, 90, 79, 0.35)")]

    fig = go.Figure(
        data=[
            go.Sankey(
                valueformat=",.0f",
                valuesuffix=" kWh",
                textfont=dict(family=TOKENS.font_family, size=12, color=TOKENS.text_primary),
                node=dict(
                    pad=18,
                    thickness=18,
                    line=dict(color=TOKENS.bg, width=1.2),
                    label=labels,
                    color=node_colors,
                ),
                link=dict(
                    source=[x[0] for x in triples],
                    target=[x[1] for x in triples],
                    value=[round(x[2], 1) for x in triples],
                    color=[x[3] for x in triples],
                ),
            )
        ]
    )
    fig.update_layout(
        template=TEMPLATE_NAME,
        font=dict(family=TOKENS.font_family, size=12, color=TOKENS.text_primary),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=HOVER_STYLE,
        height=340,
        margin=dict(l=10, r=10, t=18, b=14),
    )
    return fig


def chart_algeria_solar_map(active_wilaya_key: str, lang: str = "en") -> go.Figure:
    """Offline-safe dark geospatial Scattergeo Solar Irradiation Atlas across 12 Algerian Wilayas."""
    rows = []
    for k, w in WILAYAS_CATALOG.items():
        rows.append(
            {
                "key": k,
                "name": f"{w.code} - {wilaya_display_name(w, lang)}",
                "lat": w.lat,
                "lon": w.lon,
                "ghi": w.annual_ghi_kwh_m2,
                "tilt": w.optimal_tilt_deg,
                "zone": wilaya_zone_name(w, lang),
                "soiling": w.soiling_risk,
                "summer_c": w.avg_temp_summer_c,
                "is_active": k == active_wilaya_key,
            }
        )
    mdf = pd.DataFrame(rows)

    fig = go.Figure()
    fig.add_trace(
        go.Scattergeo(
            lat=mdf["lat"],
            lon=mdf["lon"],
            text=mdf["name"],
            customdata=np.stack([mdf["ghi"], mdf["tilt"], mdf["zone"], mdf["soiling"], mdf["summer_c"]], axis=-1),
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Zone: %{customdata[2]}<br>"
                "Annual GHI: <b>%{customdata[0]:.0f} kWh/m²/yr</b><br>"
                "Optimal PV Tilt: %{customdata[1]}° South<br>"
                "Summer Avg Temp: %{customdata[4]}°C | Soiling: %{customdata[3]}"
                "<extra></extra>"
            ),
            mode="markers+text",
            textposition="top center",
            textfont=dict(size=10, color=TOKENS.text_primary),
            marker=dict(
                size=13,
                color=mdf["ghi"],
                colorscale=[
                    [0.0, "#38BDF8"],
                    [0.45, "#84CC16"],
                    [0.80, TOKENS.accent_lime],
                    [1.0, "#FACC15"],
                ],
                cmin=1700,
                cmax=2550,
                line=dict(width=1.4, color=TOKENS.bg),
                colorbar=dict(
                    title=dict(text="GHI<br>(kWh/m²)", font=dict(size=10.5, color=TOKENS.text_secondary)),
                    tickfont=dict(size=10, color=TOKENS.text_muted),
                    thickness=12,
                    len=0.72,
                    outlinewidth=0,
                ),
            ),
            name="DZ Solar Atlas",
            showlegend=False,
        )
    )

    act = mdf.loc[mdf["is_active"]]
    if not act.empty:
        fig.add_trace(
            go.Scattergeo(
                lat=act["lat"],
                lon=act["lon"],
                mode="markers",
                marker=dict(
                    size=24,
                    color=TOKENS.accent_lime_soft,
                    line=dict(width=2.6, color=TOKENS.accent_lime),
                ),
                hoverinfo="skip",
                name="Active Site",
                showlegend=False,
            )
        )

    fig.update_geos(
        resolution=50,
        bgcolor="rgba(0,0,0,0)",
        showframe=True,
        framecolor=TOKENS.border,
        showcountries=True,
        countrycolor="#2F342A",
        showcoastlines=True,
        coastlinecolor="#3E4538",
        showland=True,
        landcolor="#161914",
        showocean=True,
        oceancolor=TOKENS.bg,
        lataxis_range=[18.5, 38.2],
        lonaxis_range=[-9.2, 12.6],
        projection_type="mercator",
    )
    fig.update_layout(
        template=TEMPLATE_NAME,
        font=dict(family=TOKENS.font_family, size=11.5, color=TOKENS.text_primary),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=HOVER_STYLE,
        height=340,
        margin=dict(l=0, r=0, t=10, b=6),
    )
    return fig


def chart_pv_waterfall(wf_df: pd.DataFrame) -> go.Figure:
    """PV conversion & loss waterfall from Theoretical STC to Net AC Energy."""
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=wf_df["measure"].tolist(),
            x=wf_df["stage"].tolist(),
            y=wf_df["kwh"].round(1).tolist(),
            text=[
                f"{v:+,.0f} kWh<br>({p:+.1f}%)" if m == "relative" else f"{v:,.0f} kWh"
                for v, p, m in zip(wf_df["kwh"], wf_df["share_pct"], wf_df["measure"], strict=True)
            ],
            textposition="outside",
            textfont=dict(size=11, color=TOKENS.text_primary),
            cliponaxis=False,
            connector=dict(line=dict(color=TOKENS.border_hover, width=1.2, dash="dot")),
            decreasing=dict(marker=dict(color=TOKENS.negative)),
            increasing=dict(marker=dict(color=TOKENS.accent_emerald)),
            totals=dict(marker=dict(color=TOKENS.accent_lime)),
        )
    )
    stc_val = float(wf_df["kwh"].iloc[0]) if not wf_df.empty else 1.0
    rel_pos = float(wf_df.loc[wf_df["measure"] == "relative", "kwh"].clip(lower=0.0).sum())
    max_y = max(stc_val + rel_pos, float(wf_df["kwh"].max()), 1.0) * 1.26
    _apply_solar_layout(fig, yaxis_title="Energy (kWh)", height=400, hovermode="closest")
    fig.update_yaxes(range=[0, max_y])
    return fig


def chart_irradiance_power_curve(annotated_df: pd.DataFrame) -> go.Figure:
    """POA Irradiance vs AC Power scatter colored by Cell Temp + Fault markers."""
    day_df = annotated_df.loc[annotated_df["irradiance_wm2"] > 20.0].copy()
    if len(day_df) > 2000:
        normal_sample = day_df.loc[~day_df["is_anomaly"]].sample(
            n=min(1600, int((~day_df["is_anomaly"]).sum())), random_state=42
        )
        anom_all = day_df.loc[day_df["is_anomaly"]]
        day_df = pd.concat([normal_sample, anom_all], ignore_index=True)

    norm = day_df.loc[~day_df["is_anomaly"]]
    pv_anom = day_df.loc[
        day_df["is_anomaly"]
        & day_df["anomaly_type"].isin(
            ["PV String / Inverter Dropout", "Heavy Dust / Sandstorm Soiling", "Inverter Thermal Derating"]
        )
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=norm["irradiance_wm2"],
            y=norm["pv_ac_kw"],
            mode="markers",
            name="Normal Operation",
            marker=dict(
                size=5.5,
                opacity=0.76,
                color=norm["cell_temp_c"],
                colorscale=[
                    [0.0, "#38BDF8"],
                    [0.45, TOKENS.accent_lime],
                    [0.78, "#FACC15"],
                    [1.0, TOKENS.negative],
                ],
                colorbar=dict(
                    title=dict(text="T_cell (°C)", font=dict(size=10.5, color=TOKENS.text_secondary)),
                    tickfont=dict(size=10, color=TOKENS.text_muted),
                    thickness=12,
                    len=0.75,
                    outlinewidth=0,
                ),
            ),
            hovertemplate="POA: %{x:.0f} W/m²<br>AC Power: %{y:.1f} kW<br>Cell Temp: %{marker.color:.1f}°C<extra></extra>",
        )
    )

    if not pv_anom.empty:
        fig.add_trace(
            go.Scatter(
                x=pv_anom["irradiance_wm2"],
                y=pv_anom["pv_ac_kw"],
                mode="markers",
                name="Detected PV Fault / Derating",
                text=pv_anom["anomaly_type"],
                marker=dict(
                    symbol="diamond",
                    size=8.8,
                    color=TOKENS.negative,
                    line=dict(width=1.1, color=TOKENS.text_primary),
                ),
                hovertemplate="<b>%{text}</b><br>POA: %{x:.0f} W/m²<br>AC Power: %{y:.1f} kW<extra></extra>",
            )
        )

    if not day_df.empty:
        env = (
            day_df.assign(bin_irr=(day_df["irradiance_wm2"] // 50) * 50)
            .groupby("bin_irr", as_index=False)["expected_pv_kw"]
            .median()
            .sort_values("bin_irr")
        )
        fig.add_trace(
            go.Scatter(
                x=env["bin_irr"],
                y=env["expected_pv_kw"],
                mode="lines",
                name="Expected Healthy Curve",
                line=dict(color=TOKENS.text_primary, width=2.2, dash="dash"),
            )
        )

    _apply_solar_layout(
        fig,
        xaxis_title="Plane-of-Array Irradiance (W/m²)",
        yaxis_title="AC Inverter Output (kW)",
        height=390,
        hovermode="closest",
    )
    return fig


def chart_anomaly_timeline(annotated_df: pd.DataFrame) -> go.Figure:
    """Timeline highlighting SolarGuard detected PV and Load anomalies."""
    step = max(len(annotated_df) // 1200, 1)
    base = annotated_df.iloc[::step]
    anoms = annotated_df.loc[annotated_df["is_anomaly"]]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=base["timestamp"],
            y=base["pv_ac_kw"],
            mode="lines",
            name="PV AC Power (kW)",
            line=dict(color=PALETTE["pv"], width=1.7),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=base["timestamp"],
            y=base["load_kw"],
            mode="lines",
            name="Facility Load (kW)",
            line=dict(color=PALETTE["load"], width=1.6),
        )
    )

    if not anoms.empty:
        y_marker = np.where(
            anoms["anomaly_type"].isin(
                ["PV String / Inverter Dropout", "Heavy Dust / Sandstorm Soiling", "Inverter Thermal Derating"]
            ),
            anoms["pv_ac_kw"],
            anoms["load_kw"],
        )
        fig.add_trace(
            go.Scatter(
                x=anoms["timestamp"],
                y=y_marker,
                mode="markers",
                name="Flagged Anomaly",
                text=anoms["anomaly_type"],
                customdata=anoms["energy_impact_kwh"],
                marker=dict(size=8.5, color=TOKENS.negative, symbol="circle-open-dot", line=dict(width=2.1)),
                hovertemplate="<b>%{text}</b><br>%{x}<br>Power: %{y:.1f} kW<br>Impact: %{customdata:.1f} kWh<extra></extra>",
            )
        )

    _apply_solar_layout(fig, yaxis_title="Power (kW)", height=360)
    return fig


def chart_load_heatmap(heatmap_pivot: pd.DataFrame) -> go.Figure:
    """24-Hour x Month electrical consumption heatmap in Obsidian-Lime palette."""
    fig = go.Figure(
        data=go.Heatmap(
            z=np.round(heatmap_pivot.values, 1),
            x=[f"{int(c):02d}:00" for c in heatmap_pivot.columns],
            y=heatmap_pivot.index.tolist(),
            colorscale=[
                [0.0, "#10120F"],
                [0.35, "#222E15"],
                [0.70, "#65A30D"],
                [1.0, TOKENS.accent_lime],
            ],
            xgap=1.5,
            ygap=1.5,
            colorbar=dict(
                title=dict(text="Avg kW", font=dict(size=11, color=TOKENS.text_secondary)),
                tickfont=dict(size=10, color=TOKENS.text_muted),
                thickness=13,
                outlinewidth=0,
            ),
            hovertemplate="Month: %{y}<br>Hour: %{x}<br>Mean Load: <b>%{z:.1f} kW</b><extra></extra>",
        )
    )
    _apply_solar_layout(
        fig,
        xaxis_title="Hour of Day (Local Time)",
        yaxis_title="Month",
        height=370,
        hovermode="closest",
    )
    return fig


def chart_load_duration_curve(ldc_df: pd.DataFrame) -> go.Figure:
    """Load Duration Curve comparing gross facility load vs net grid import after PV+ESS."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=ldc_df["pct_hours"],
            y=ldc_df["facility_load_kw"],
            mode="lines",
            name="Gross Facility Demand (kW)",
            line=dict(color=TOKENS.accent_lime, width=2.4),
            fill="tozeroy",
            fillcolor=TOKENS.accent_lime_soft,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=ldc_df["pct_hours"],
            y=ldc_df["net_grid_import_kw"],
            mode="lines",
            name="Net Grid Import w/ SolarGuard (kW)",
            line=dict(color=TOKENS.negative, width=2.2, dash="dash"),
            fill="tozeroy",
            fillcolor=TOKENS.negative_soft,
        )
    )
    _apply_solar_layout(
        fig,
        xaxis_title="Percentage of Time Load Exceeded (%)",
        yaxis_title="Demand (kW)",
        height=370,
    )
    return fig


def chart_diurnal_profiles(diurnal_df: pd.DataFrame) -> go.Figure:
    """Workweek (Sun-Thu) vs Weekend (Fri-Sat) diurnal load profile with P10-P90 envelope + PV."""
    fig = go.Figure()
    work_d = diurnal_df.loc[diurnal_df["day_type"] == "Workweek (Sun-Thu)"]
    wknd_d = diurnal_df.loc[diurnal_df["day_type"] == "Weekend (Fri-Sat)"]

    if not work_d.empty:
        fig.add_trace(
            go.Scatter(
                x=work_d["hour"],
                y=work_d["p90_load_kw"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=work_d["hour"],
                y=work_d["p10_load_kw"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(56, 189, 248, 0.16)",
                name="Workweek P10–P90 Band",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=work_d["hour"],
                y=work_d["mean_load_kw"],
                mode="lines+markers",
                name="Workweek Mean Load (Sun–Thu)",
                line=dict(color=TOKENS.accent_cyan, width=2.3),
                marker=dict(size=5),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=work_d["hour"],
                y=work_d["mean_pv_kw"],
                mode="lines",
                name="Mean Solar PV Output",
                line=dict(color=TOKENS.accent_lime, width=2.3, dash="dot"),
            )
        )

    if not wknd_d.empty:
        fig.add_trace(
            go.Scatter(
                x=wknd_d["hour"],
                y=wknd_d["mean_load_kw"],
                mode="lines+markers",
                name="Weekend Mean Load (Fri–Sat)",
                line=dict(color=TOKENS.accent_emerald, width=2.0),
                marker=dict(size=5),
            )
        )

    _apply_solar_layout(fig, xaxis_title="Hour of Day (0–23h)", yaxis_title="Power (kW)", height=370)
    return fig


def chart_tou_breakdown(tou_df: pd.DataFrame) -> go.Figure:
    """Time-of-Use tariff band energy comparison."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=tou_df["tou_band"],
            y=tou_df["load_kwh"],
            name="Facility Load (kWh)",
            marker_color=TOKENS.bar_secondary,
        )
    )
    fig.add_trace(
        go.Bar(
            x=tou_df["tou_band"],
            y=tou_df["pv_kwh"],
            name="PV Generated (kWh)",
            marker_color=TOKENS.accent_lime,
        )
    )
    fig.add_trace(
        go.Bar(
            x=tou_df["tou_band"],
            y=tou_df["grid_import_kwh"],
            name="Net Grid Import (kWh)",
            marker_color=TOKENS.negative,
        )
    )
    fig.add_trace(
        go.Bar(
            x=tou_df["tou_band"],
            y=tou_df["battery_discharge_kwh"],
            name="Battery Discharged (kWh)",
            marker_color=TOKENS.accent_emerald,
        )
    )
    fig.update_layout(barmode="group")
    _apply_solar_layout(fig, yaxis_title="Total Energy (kWh)", height=360)
    return fig


def chart_fft_spectrum(fft_df: pd.DataFrame) -> go.Figure:
    """FFT Periodicity spectrum revealing dominant load cycles (12h, 24h, 168h)."""
    max_amp = float(fft_df["amplitude_kw"].max()) if not fft_df.empty else 0.0
    colors = np.where(fft_df["amplitude_kw"] >= max_amp * 0.99, TOKENS.accent_lime, TOKENS.bar_secondary)
    fig = go.Figure(
        go.Bar(
            x=fft_df["period_hours"],
            y=fft_df["amplitude_kw"],
            marker=dict(color=colors, line=dict(color=TOKENS.border_hover, width=0.6)),
            width=1.4,
            name="Spectral Amplitude (kW)",
            hovertemplate="Cycle Period: <b>%{x:.1f} h</b><br>Harmonic Amplitude: %{y:.2f} kW<extra></extra>",
        )
    )
    _apply_solar_layout(
        fig,
        xaxis_title="Cycle Period (Hours — e.g. 12h Semi-Diurnal, 24h Diurnal, 168h Weekly)",
        yaxis_title="Harmonic Amplitude (kW)",
        height=340,
        hovermode="closest",
    )
    return fig


def chart_forecast_horizon(
    backtest_df: pd.DataFrame,
    forecast_df: pd.DataFrame,
    target_label: str,
    color_hex: str,
) -> go.Figure:
    """Combined Holdout Actual vs Model + 7-Day Seasonal Baseline + Future Quantile Forecast (P10-P90)."""
    bt = backtest_df.iloc[-96:] if len(backtest_df) > 96 else backtest_df
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=bt["timestamp"],
            y=bt["actual"],
            mode="lines",
            name=f"Historical Actual ({target_label})",
            line=dict(color=TOKENS.text_primary, width=2.0),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=bt["timestamp"],
            y=bt["predicted_p50"],
            mode="lines",
            name="ML Backtest Fit (P50)",
            line=dict(color=TOKENS.text_muted, width=1.6, dash="dot"),
        )
    )

    if not bt.empty and not forecast_df.empty:
        anchor_row = pd.DataFrame(
            {
                "timestamp": [bt["timestamp"].iloc[-1]],
                "forecast_p50": [float(bt["actual"].iloc[-1])],
                "forecast_p10": [float(bt["actual"].iloc[-1])],
                "forecast_p90": [float(bt["actual"].iloc[-1])],
            }
        )
        fc_plot = pd.concat(
            [anchor_row, forecast_df[["timestamp", "forecast_p50", "forecast_p10", "forecast_p90"]]],
            ignore_index=True,
        )
    else:
        fc_plot = forecast_df

    is_lime = color_hex.upper() == TOKENS.accent_lime.upper()
    band_rgba = "rgba(182, 245, 0, 0.20)" if is_lime else "rgba(56, 189, 248, 0.20)"

    fig.add_trace(
        go.Scatter(
            x=fc_plot["timestamp"],
            y=fc_plot["forecast_p90"],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=fc_plot["timestamp"],
            y=fc_plot["forecast_p10"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor=band_rgba,
            name="Forecast P10–P90 Confidence",
        )
    )

    if "baseline_p50" in forecast_df.columns and not forecast_df.empty:
        fig.add_trace(
            go.Scatter(
                x=forecast_df["timestamp"],
                y=forecast_df["baseline_p50"],
                mode="lines",
                name="7-Day Naive Baseline",
                line=dict(color=TOKENS.text_muted, width=1.5, dash="dashdot"),
            )
        )

    fig.add_trace(
        go.Scatter(
            x=fc_plot["timestamp"],
            y=fc_plot["forecast_p50"],
            mode="lines",
            name="ML Ahead Forecast (P50)",
            line=dict(color=color_hex, width=2.6),
        )
    )

    if not bt.empty:
        split_iso = pd.Timestamp(bt["timestamp"].iloc[-1]).isoformat()
        fig.add_vline(x=split_iso, line_width=1.4, line_dash="dash", line_color="rgba(242, 244, 238, 0.32)")

    _apply_solar_layout(fig, yaxis_title="Power (kW)", height=400)
    return fig


def chart_feature_importance(importance_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of ML model feature importance (top driver highlighted in Lime)."""
    n = len(importance_df)
    bar_colors = [TOKENS.accent_lime if i == n - 1 else TOKENS.bar_secondary for i in range(n)]
    fig = go.Figure(
        go.Bar(
            x=importance_df["importance_pct"],
            y=importance_df["feature"],
            orientation="h",
            marker=dict(color=bar_colors, line=dict(color=TOKENS.border_hover, width=0.6)),
            text=[f"{v:.1f}%" for v in importance_df["importance_pct"]],
            textposition="outside",
            textfont=dict(size=11, color=TOKENS.text_primary),
        )
    )
    max_x = max(float(importance_df["importance_pct"].max()), 10.0) * 1.25
    _apply_solar_layout(fig, xaxis_title="Relative Importance (%)", height=340, hovermode="closest")
    fig.update_xaxes(range=[0, max_x], showgrid=True, gridcolor=TOKENS.gridline)
    fig.update_yaxes(showgrid=False)
    return fig


def chart_battery_dispatch_comparison(base_df: pd.DataFrame, sim_df: pd.DataFrame) -> go.Figure:
    """7-Day sample operational comparison of Baseline vs Proposed PV+ESS Sizing."""
    win = min(168, len(sim_df))
    b_win = base_df.iloc[-win:]
    s_win = sim_df.iloc[-win:]

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.09,
        row_heights=[0.55, 0.45],
    )

    fig.add_trace(
        go.Scatter(
            x=b_win["timestamp"],
            y=b_win["grid_import_kw"],
            name="Baseline Grid Import (kW)",
            line=dict(color=TOKENS.text_muted, width=1.8, dash="dot"),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=s_win["timestamp"],
            y=s_win["grid_import_kw"],
            name="Proposed Grid Import (kW)",
            line=dict(color=TOKENS.negative, width=2.2),
            fill="tozeroy",
            fillcolor=TOKENS.negative_soft,
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=s_win["timestamp"],
            y=s_win["pv_ac_kw"],
            name="Proposed PV Output (kW)",
            line=dict(color=TOKENS.accent_lime, width=2.0),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=s_win["timestamp"],
            y=s_win["battery_soc_pct"],
            name="Proposed Battery SoC (%)",
            line=dict(color=TOKENS.accent_emerald, width=2.1),
            fill="tozeroy",
            fillcolor="rgba(52, 211, 153, 0.15)",
        ),
        row=2,
        col=1,
    )

    _apply_solar_layout(fig, height=420)
    fig.update_yaxes(title=dict(text="Power (kW)"), row=1, col=1)
    fig.update_yaxes(title=dict(text="SoC (%)"), range=[0, 105], row=2, col=1)
    return fig


def chart_cashflow_projection(cashflow_df: pd.DataFrame, currency_symbol: str) -> go.Figure:
    """25-Year Annual Net Cash Flow bars + Cumulative Nominal & Discounted Cash Flow curves."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=cashflow_df["Year"],
            y=cashflow_df["Annual Cash Flow"],
            name=f"Annual Cash Flow ({currency_symbol})",
            marker_color=np.where(cashflow_df["Annual Cash Flow"] >= 0, TOKENS.bar_secondary, TOKENS.negative),
            opacity=0.85,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=cashflow_df["Year"],
            y=cashflow_df["Cumulative Cash Flow"],
            mode="lines+markers",
            name=f"Cumulative Nominal CF ({currency_symbol})",
            line=dict(color=TOKENS.accent_lime, width=2.6),
            marker=dict(size=5.5),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=cashflow_df["Year"],
            y=cashflow_df["Cumulative Discounted CF"],
            mode="lines",
            name=f"Cumulative Discounted NPV ({currency_symbol})",
            line=dict(color=TOKENS.accent_cyan, width=2.2, dash="dash"),
        )
    )
    fig.add_hline(y=0, line_width=1.4, line_color=TOKENS.border_hover)
    _apply_solar_layout(
        fig,
        xaxis_title="Project Year (0 = CAPEX Commissioning)",
        yaxis_title=f"Cash Flow ({currency_symbol})",
        height=390,
    )
    return fig


def chart_monthly_bills(monthly_df: pd.DataFrame, currency_symbol: str) -> go.Figure:
    """Monthly electricity bill comparison Before vs After SolarGuard PV+ESS."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=monthly_df["month"],
            y=monthly_df["baseline_bill"],
            name=f"Baseline Grid Bill ({currency_symbol})",
            marker_color=TOKENS.bar_muted,
        )
    )
    fig.add_trace(
        go.Bar(
            x=monthly_df["month"],
            y=monthly_df["solarguard_bill"],
            name=f"Net Bill w/ SolarGuard ({currency_symbol})",
            marker_color=TOKENS.accent_cyan,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["month"],
            y=monthly_df["net_savings"],
            mode="lines+markers",
            name=f"Monthly Savings ({currency_symbol})",
            line=dict(color=TOKENS.accent_lime, width=2.5),
            marker=dict(size=6),
        )
    )
    fig.update_layout(barmode="group")
    _apply_solar_layout(
        fig,
        xaxis_title="Billing Month",
        yaxis_title=f"Amount ({currency_symbol})",
        height=370,
    )
    return fig


def chart_correlation_heatmap(corr_df: pd.DataFrame, labels: list[str]) -> go.Figure:
    """Dark-harmonized multivariate Pearson correlation matrix."""
    fig = go.Figure(
        data=go.Heatmap(
            z=corr_df.values,
            x=labels,
            y=labels,
            zmin=-1,
            zmax=1,
            colorscale=[
                [0.0, TOKENS.negative],
                [0.5, "#1A1D18"],
                [1.0, TOKENS.accent_lime],
            ],
            text=corr_df.values,
            texttemplate="%{text:.2f}",
            textfont=dict(size=10, color=TOKENS.text_primary),
            colorbar=dict(
                title=dict(text="r", font=dict(size=11, color=TOKENS.text_secondary)),
                tickfont=dict(size=10, color=TOKENS.text_muted),
                thickness=11,
                outlinewidth=0,
            ),
            hovertemplate="%{x} × %{y}<br>Pearson r: <b>%{z:.2f}</b><extra></extra>",
        )
    )
    _apply_solar_layout(fig, height=345, hovermode="closest")
    return fig
