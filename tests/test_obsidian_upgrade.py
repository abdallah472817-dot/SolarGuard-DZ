"""Tests for Obsidian-Lime tokens, WCAG contrast, validator, z>3 bars, heatmap, scenarios, insights & PDF."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import plotly.io as pio

from solarguard.analytics import (
    compute_executive_kpis,
    compute_highlighted_bar_series,
    compute_period_deltas,
    compute_scenario_comparison,
    compute_weekday_hour_heatmap,
)
from solarguard.anomaly import detect_energy_anomalies
from solarguard.charts import (
    chart_energy_breakdown_donut,
    chart_highlighted_energy_bars,
    chart_scenario_comparison,
    chart_weekday_hour_heatmap,
)
from solarguard.config import TARIFF_PROFILES
from solarguard.data_generator import generate_facility_telemetry
from solarguard.data_loader import validate_telemetry_dataframe
from solarguard.economics import compute_lifecycle_economics
from solarguard.exporter import build_pdf_audit_report
from solarguard.forecasting import run_energy_forecast
from solarguard.insights import (
    answer_data_question,
    compute_automated_insights,
    get_suggested_questions,
)
from solarguard.ui.tokens import (
    TEMPLATE_NAME,
    TOKENS,
    format_compact_number,
    format_energy_auto,
    wcag_contrast_ratio,
)


def test_obsidian_lime_tokens_wcag_contrast_and_number_formatting():
    assert TOKENS.bg == "#0B0C0A"
    assert TOKENS.card == "#141613"
    assert TOKENS.border == "#23261F"
    assert TOKENS.accent_lime == "#B6F500"
    assert TOKENS.text_primary == "#F2F4EE"
    assert TOKENS.text_muted == "#8A9080"
    assert TOKENS.negative == "#FF5A4F"
    assert TOKENS.radius_px == 16
    assert TEMPLATE_NAME in pio.templates

    # WCAG 2.1 AA / AAA contrast ratios on Obsidian surfaces
    assert wcag_contrast_ratio(TOKENS.text_primary, TOKENS.bg) >= 15.0
    assert wcag_contrast_ratio(TOKENS.text_primary, TOKENS.card) >= 14.0
    assert wcag_contrast_ratio(TOKENS.accent_lime, TOKENS.card) >= 11.0
    assert wcag_contrast_ratio(TOKENS.text_muted, TOKENS.card) >= 4.5
    assert wcag_contrast_ratio(TOKENS.negative, TOKENS.card) >= 4.5

    # Compact number formatting (1,234 / 12.5k / 1.2M)
    assert format_compact_number(1234, 0) == "1,234"
    assert format_compact_number(12500, 1) == "12.5k"
    assert format_compact_number(1200000, 1) == "1.2M"

    num_kwh, u_kwh = format_energy_auto(4250.0)
    assert u_kwh == "kWh" and num_kwh == "4,250"
    num_mwh, u_mwh = format_energy_auto(425000.0)
    assert u_mwh == "MWh" and num_mwh == "425.0"


def test_dataset_validator_catches_invalid_inputs_with_clear_errors():
    df_valid = generate_facility_telemetry("oran_industrial", "Oran", year=2026).iloc[:120]
    res_ok = validate_telemetry_dataframe(df_valid)
    assert res_ok.is_valid is True
    assert len(res_ok.errors) == 0
    assert res_ok.row_count == 120

    # Empty DataFrame
    res_empty = validate_telemetry_dataframe(pd.DataFrame())
    assert res_empty.is_valid is False
    assert any("empty" in e.lower() for e in res_empty.errors)

    # Missing timestamp & load
    res_missing = validate_telemetry_dataframe(pd.DataFrame({"foo": [1, 2, 3]}))
    assert res_missing.is_valid is False
    assert len(res_missing.errors) >= 1

    # Negative load advisory warning
    df_neg = df_valid.copy()
    df_neg.loc[0, "load_kw"] = -25.0
    res_neg = validate_telemetry_dataframe(df_neg)
    assert any("negative" in w.lower() for w in res_neg.warnings)


def test_period_deltas_zscore_bars_weekday_heatmap_and_scenarios():
    full_df = generate_facility_telemetry("oran_industrial", "Oran", year=2026)
    sub_df = full_df.iloc[2000:2720].reset_index(drop=True)
    tariff = TARIFF_PROFILES["sonelgaz_mt_tou"]

    deltas = compute_period_deltas(sub_df, full_df, 250.0, 300.0, tariff)
    assert set(deltas.keys()) == {"pv", "load", "autarky", "pr", "savings", "co2"}

    # Inject a clear > 3 sigma spike and verify z-score > 3 outlier detection + max bar highlight
    spiked = sub_df.copy()
    spiked.loc[100, "load_kw"] = float(spiked["load_kw"].mean() + 8.0 * spiked["load_kw"].std())
    bar_1h = compute_highlighted_bar_series(spiked, metric_col="load_kw", freq_key="1h")
    assert bar_1h["hourly_z3_count"] >= 1
    assert bar_1h["anomaly_count"] >= 1
    assert int(bar_1h["bars_df"]["is_max"].sum()) == 1
    assert bar_1h["unit"] == "kW"

    bar_1d = compute_highlighted_bar_series(spiked, metric_col="load_kw", freq_key="1D")
    assert bar_1d["unit"] == "kWh"
    assert int(bar_1d["bars_df"]["is_max"].sum()) == 1

    wh = compute_weekday_hour_heatmap(sub_df, metric_col="load_kw")
    assert wh["pivot_df"].shape == (7, 24)
    assert 0 <= wh["peak_hour"] <= 23
    assert 0.0 < wh["after_18_share_pct"] < 100.0

    sc_df = compute_scenario_comparison(sub_df, 250.0, 300.0, 120.0, tariff)
    assert len(sc_df) == 3
    assert sc_df["Scenario"].tolist() == [
        "Grid-Only Baseline",
        "Solar PV Only",
        "Solar PV + Battery ESS",
    ]
    # Monotonic autarky & bill improvement: Grid-Only < PV Only < PV + Battery ESS
    assert sc_df["Self-Sufficiency (%)"].iloc[0] == 0.0
    assert sc_df["Self-Sufficiency (%)"].iloc[2] >= sc_df["Self-Sufficiency (%)"].iloc[1] > 0.0
    assert sc_df["Period Bill"].iloc[2] <= sc_df["Period Bill"].iloc[1] < sc_df["Period Bill"].iloc[0]


def test_seven_day_forecast_baseline_insights_qa_pdf_and_new_charts():
    df = generate_facility_telemetry("oran_industrial", "Oran", year=2026).iloc[:900].reset_index(drop=True)
    tariff = TARIFF_PROFILES["sonelgaz_mt_tou"]
    kpis = compute_executive_kpis(df, 250.0, 300.0, tariff)
    assert len(kpis["spark_savings"]) == len(kpis["spark_pv"])
    assert len(kpis["spark_co2"]) == len(kpis["spark_pv"])

    fc = run_energy_forecast(df, target_col="load_kw", horizon_hours=72)
    assert "baseline_p50" in fc["backtest_df"].columns
    assert "baseline_p50" in fc["forecast_df"].columns
    assert fc["metrics"]["baseline_mae"] > 0.0
    assert "skill_vs_baseline_pct" in fc["metrics"]

    bar_stats = compute_highlighted_bar_series(df, "load_kw", "1D")
    wh_stats = compute_weekday_hour_heatmap(df, "load_kw")
    sc_df = compute_scenario_comparison(df, 250.0, 300.0, 120.0, tariff)

    ins_a = compute_automated_insights(kpis, wh_stats, bar_stats, "DA", lang="en")
    # Scaling load changes computed insight text dynamically (not hardcoded)
    df_scaled = df.copy()
    df_scaled["load_kw"] = df_scaled["load_kw"] * 1.75
    kpis_b = compute_executive_kpis(df_scaled, 250.0, 300.0, tariff)
    wh_b = compute_weekday_hour_heatmap(df_scaled, "load_kw")
    bar_b = compute_highlighted_bar_series(df_scaled, "load_kw", "1D")
    ins_b = compute_automated_insights(kpis_b, wh_b, bar_b, "DA", lang="en")
    assert ins_a[0]["text"] != ins_b[0]["text"]

    for lg in ("en", "fr", "ar"):
        qs = get_suggested_questions(lg)
        assert len(qs) == 4
        for q in qs:
            ans = answer_data_question(q, df, kpis, wh_stats, bar_stats, sc_df, tariff, lang=lg)
            assert len(ans) > 30

    # Binary PDF report verification
    econ = compute_lifecycle_economics(df, tariff, 250.0, 300.0, 118000.0, 46000.0)
    anom = detect_energy_anomalies(df, 250.0, 0.025, 6.0)
    pdf_bytes = build_pdf_audit_report(
        site_label="Oran Industrial Plant",
        wilaya_name="Oran",
        kpis=kpis,
        econ=econ,
        anom_summary=anom["summary"],
        incidents_df=anom["incidents_df"],
        currency_symbol="DA",
    )
    assert pdf_bytes.startswith(b"%PDF-1.")
    assert len(pdf_bytes) > 1500

    # Serialize new Obsidian-Lime charts
    for fig in (
        chart_highlighted_energy_bars(bar_stats, "Facility Demand"),
        chart_energy_breakdown_donut(kpis, lang="en"),
        chart_weekday_hour_heatmap(wh_stats, unit="kW"),
        chart_scenario_comparison(sc_df, "DA"),
    ):
        assert fig.layout.paper_bgcolor == "rgba(0,0,0,0)"
        assert len(fig.to_json()) > 100


def test_zero_ellipsis_placeholders_across_codebase():
    root = Path(__file__).resolve().parent.parent
    py_files = [root / "app.py", *sorted((root / "solarguard").rglob("*.py"))]
    offenders = []
    for path in py_files:
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and node.value is Ellipsis:
                offenders.append(f"{path.relative_to(root)}:{node.lineno} (AST Ellipsis)")
        triple_dot = "." * 3
        if triple_dot in src:
            offenders.append(f"{path.relative_to(root)} (substring triple-dot)")
    assert offenders == [], f"Found forbidden ellipsis in codebase: {offenders}"
