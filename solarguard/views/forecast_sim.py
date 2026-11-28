"""Page 4: ML Quantile Energy Forecasting (with 7-Day Baseline) & Interactive PV + ESS Simulator."""

from __future__ import annotations

import numpy as np
import streamlit as st

from solarguard.analytics import (
    compute_executive_kpis,
    recommend_optimal_sizing,
    simulate_custom_sizing,
)
from solarguard.charts import (
    chart_battery_dispatch_comparison,
    chart_feature_importance,
    chart_forecast_horizon,
)
from solarguard.config import PALETTE, bi
from solarguard.ui import AppContext, cached_run_forecast, render_page_banner, render_section_header
from solarguard.ui.tokens import format_compact_number


def render_forecast_sim_page(ctx: AppContext) -> None:
    """Render ML P10/P50/P90 forecaster benchmarked against 7-day seasonal baseline & ESS sizing lab."""
    lg = ctx.lang
    render_page_banner(
        ctx,
        page_title=bi(
            lg,
            "ML Energy Forecasting & Interactive PV + Battery ESS Simulator",
            "Prévision IA Quantile & Simulateur de Dimensionnement PV + BESS",
            "التنبؤ الذكي بالطاقة ومختبر تحجيم الألواح الشمسية والبطاريات",
        ),
        subtitle=bi(
            lg,
            "Strictly causal quantile HistGradientBoosting forecasts (P10/P50/P90 vs 7-day baseline) and prescriptive microgrid sizing lab.",
            "Modèles Gradient Boosting Quantiles strictement causaux (P10/P50/P90 vs référence 7j) et laboratoire de dimensionnement.",
            "نماذج التعلم الآلي الاحتمالية السببية (P10/P50/P90 مقارنة بخط الأساس لـ 7 أيام) ومحاكاة التصميم الأمثل للشبكة المصغرة.",
        ),
    )

    tab_fc, tab_sim = st.tabs(
        [
            bi(
                lg,
                "🤖 ML Forecaster & 7-Day Baseline",
                "🤖 Prévision IA & Référence 7j",
                "🤖 التنبؤ الذكي وخط الأساس لـ 7 أيام",
            ),
            bi(
                lg,
                "🔋 PV + Battery ESS Sizing Lab",
                "🔋 Dimensionnement PV + Batterie",
                "🔋 مختبر تحجيم الألواح والبطاريات",
            ),
        ]
    )

    with tab_fc:
        c_tgt, c_hor = st.columns([0.55, 0.45])
        with c_tgt:
            target_col = st.radio(
                bi(lg, "Forecast Target", "Série Cible", "المتغير المستهدف للتنبؤ"),
                options=["load_kw", "pv_ac_kw"],
                format_func=lambda c: (
                    bi(lg, "Electrical Load (kW)", "Charge Électrique (kW)", "الحمل الكهربائي (kW)")
                    if c == "load_kw"
                    else bi(lg, "Solar PV Output (kW)", "Production Solaire PV (kW)", "إنتاج الطاقة الشمسية (kW)")
                ),
                horizontal=True,
                key="fc_target_radio",
            )
        with c_hor:
            horizon_h = st.select_slider(
                bi(
                    lg,
                    "Ahead Forecast Horizon (Hours)",
                    "Horizon de Prévision (Heures)",
                    "أفق التنبؤ المستقبلي (بالساعات)",
                ),
                options=[24, 48, 72, 120, 168],
                value=72,
                key="fc_horizon_slider",
            )

        if len(ctx.df) < 48:
            st.warning(
                bi(
                    lg,
                    "Select at least 48 hours of data in the sidebar to train the ML forecaster.",
                    "Sélectionnez au moins 48 heures de données pour entraîner le modèle de prévision.",
                    "يرجى اختيار 48 ساعة من البيانات على الأقل لتدريب نموذج التنبؤ الذكي.",
                )
            )
        else:
            fc_load = cached_run_forecast(ctx.df, target_col="load_kw", horizon_hours=int(horizon_h))
            fc_pv = cached_run_forecast(ctx.df, target_col="pv_ac_kw", horizon_hours=int(horizon_h))
            fc_res = fc_load if target_col == "load_kw" else fc_pv

            m = fc_res["metrics"]
            fut_df = fc_res["forecast_df"]
            total_fut_kwh = float(fut_df["forecast_p50"].sum())
            base_fut_kwh = (
                float(fut_df["baseline_p50"].sum()) if "baseline_p50" in fut_df.columns else total_fut_kwh
            )
            peak_fut_kw = float(fut_df["forecast_p50"].max())

            net_grid_fut = np.maximum(
                fc_load["forecast_df"]["forecast_p50"].to_numpy()
                - fc_pv["forecast_df"]["forecast_p50"].to_numpy(),
                0.0,
            )
            expected_net_import_kwh = float(net_grid_fut.sum())

            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric(
                bi(lg, "Causal Holdout R²", "R² Validation Causale", "معامل التحديد السببي R²"),
                f"{m['r2']:.3f}",
                delta=f"+{m['holdout_hours']}h causal split",
                help=bi(
                    lg,
                    "Out-of-sample coefficient of determination on chronological holdout hours.",
                    "Coefficient de détermination hors-échantillon sur la fenêtre causale de test.",
                    "معامل التحديد خارج العينة على ساعات الاختبار الزمنية المتتالية.",
                ),
            )
            k2.metric(
                bi(lg, "ML Holdout MAE", "MAE Modèle IA", "خطأ النموذج MAE"),
                f"{m['mae']:.2f} kW",
                delta=f"{m['skill_vs_baseline_pct']:+.1f}% vs 7d baseline",
                help=bi(
                    lg,
                    f"ML Mean Absolute Error ({m['nmae_pct']:.1f}% nMAE) vs 7-day seasonal-naive baseline MAE ({m['baseline_mae']:.2f} kW).",
                    f"Erreur absolue moyenne IA ({m['nmae_pct']:.1f}% nMAE) vs référence saisonnière 7 jours ({m['baseline_mae']:.2f} kW).",
                    f"متوسط الخطأ المطلق للنموذج مقارنة بخط الأساس الموسمي لـ 7 أيام ({m['baseline_mae']:.2f} kW).",
                ),
            )
            k3.metric(
                bi(lg, "7-Day Baseline MAE", "MAE Référence 7j", "خطأ خط الأساس (7 أيام)"),
                f"{m['baseline_mae']:.2f} kW",
                delta=f"RMSE {m['rmse']:.2f} kW",
                delta_color="off",
                help=bi(
                    lg,
                    "7-day (168h) seasonal-naive persistence benchmark (same weekday & hour one week prior).",
                    "Référence saisonnière naïve à 7 jours (même jour et heure la semaine précédente).",
                    "معيار المقارنة المرجعي لـ 7 أيام (نفس اليوم والساعة في الأسبوع السابق).",
                ),
            )
            fut_vs_base_pct = (
                100.0 * (total_fut_kwh - base_fut_kwh) / max(base_fut_kwh, 1.0) if base_fut_kwh > 0 else 0.0
            )
            k4.metric(
                bi(lg, f"Next {horizon_h}h Forecast", f"Prévision {horizon_h}h", f"توقع {horizon_h} ساعة القادمة"),
                f"{format_compact_number(total_fut_kwh, 1)} kWh",
                delta=f"{fut_vs_base_pct:+.1f}% vs 7d base",
                help=bi(
                    lg,
                    f"Cumulative P50 energy over next {horizon_h}h (Peak: {peak_fut_kw:,.1f} kW; 7-day baseline: {base_fut_kwh:,.0f} kWh).",
                    f"Énergie cumulée P50 sur {horizon_h}h (Pointe : {peak_fut_kw:,.1f} kW ; base 7j : {base_fut_kwh:,.0f} kWh).",
                    f"إجمالي الطاقة المتوقعة P50 خلال {horizon_h} ساعة (الذروة: {peak_fut_kw:,.1f} kW).",
                ),
            )
            k5.metric(
                bi(
                    lg,
                    f"Expected Net Grid ({horizon_h}h)",
                    f"Import Réseau Prévu ({horizon_h}h)",
                    f"صافي استيراد الشبكة ({horizon_h}h)",
                ),
                f"{format_compact_number(expected_net_import_kwh, 1)} kWh",
                delta=bi(lg, "Load − PV balance", "Bilan Charge − PV", "ميزان الحمل − الشمس"),
                delta_color="off",
            )

            col_main, col_imp = st.columns([0.68, 0.32])
            with col_main:
                with st.container(border=True):
                    render_section_header(
                        bi(
                            lg,
                            "Causal Backtest, 7-Day Seasonal Baseline & Ahead Forecast (P10–P90)",
                            "Validation Causale, Référence 7 Jours & Prévision P10–P90",
                            "الاختبار السببي وخط الأساس لـ 7 أيام والتنبؤ المستقبلي (P10–P90)",
                        )
                    )
                    t_label = "Load kW" if target_col == "load_kw" else "Solar PV kW"
                    c_hex = PALETTE["load"] if target_col == "load_kw" else PALETTE["pv"]
                    st.plotly_chart(
                        chart_forecast_horizon(fc_res["backtest_df"], fut_df, t_label, c_hex),
                        width="stretch",
                    )

            with col_imp:
                with st.container(border=True):
                    render_section_header(
                        bi(
                            lg,
                            "Permutation Feature Importance",
                            "Importance des Variables (Permutation)",
                            "الأهمية النسبية للمتغيرات التفسيرية",
                        )
                    )
                    st.plotly_chart(chart_feature_importance(fc_res["importance_df"]), width="stretch")

    with tab_sim:
        peak_ld = max(ctx.kpis["peak_load_kw"], 25.0)
        ref_pv = max(ctx.pv_capacity_kwp, peak_ld * 1.1, 25.0)
        max_pv_bound = float(max(round(ref_pv * 3.0, -1), 100.0))
        max_ess_bound = float(max(round(ref_pv * 4.5, -1), round(ctx.battery_capacity_kwh * 3.0, -1), 250.0))
        max_pcs_bound = float(max(round(max_ess_bound * 0.8, -1), round(peak_ld * 2.0, -1), 100.0))

        with st.container(border=True):
            top_l, top_r = st.columns([0.55, 0.45], vertical_alignment="center")
            with top_l:
                render_section_header(
                    bi(
                        lg,
                        "Configure Proposed PV + Battery ESS Architecture",
                        "Architecture PV + Batterie Proposée",
                        "ضبط البنية المقترحة للألواح الشمسية ونظام تخزين البطاريات",
                    )
                )
            with top_r:
                strat = st.selectbox(
                    bi(lg, "Sizing Strategy Preset", "Stratégie de Dimensionnement", "إستراتيجية التحجيم الهندسي"),
                    options=["custom", "balanced", "peak_shaving", "zero_export"],
                    format_func=lambda s: {
                        "custom": bi(
                            lg,
                            "Manual Custom Sliders",
                            "Réglage Manuel Personnalisé",
                            "ضبط يدوي مخصص للمؤشرات",
                        ),
                        "balanced": bi(
                            lg,
                            "✨ Auto-Size: Balanced High Autarky (~80%)",
                            "✨ Auto : Haute Autonomie (~80%)",
                            "✨ تحجيم تلقائي: اكتفاء ذاتي متوازن (~80%)",
                        ),
                        "peak_shaving": bi(
                            lg,
                            "⚡ Auto-Size: Evening Peak Shaving",
                            "⚡ Auto : Écrêtement Pointe Soir",
                            "⚡ تحجيم تلقائي: تقليص ذروة المساء",
                        ),
                        "zero_export": bi(
                            lg,
                            "🛡️ Auto-Size: Zero-Export Self-Use",
                            "🛡️ Auto : Autoconsommation Sans Export",
                            "🛡️ تحجيم تلقائي: استهلاك ذاتي بدون تصدير",
                        ),
                    }[s],
                    key="sim_strategy_mode",
                    label_visibility="collapsed",
                )

            if strat != "custom":
                rec = recommend_optimal_sizing(ctx.df, strategy=strat)
                def_pv = float(min(rec["pv_kwp"], max_pv_bound))
                def_ess = float(min(rec["ess_kwh"], max_ess_bound))
                def_pcs = float(min(rec["ess_kw"], max_pcs_bound))
            else:
                def_pv = float(min(round(ref_pv * 1.25, 0), max_pv_bound))
                def_ess = float(min(round(max(ctx.battery_capacity_kwh * 1.35, ref_pv * 1.2), 0), max_ess_bound))
                def_pcs = float(min(round(max(ctx.battery_max_kw * 1.25, def_ess * 0.45, 20.0), 0), max_pcs_bound))

            pv_step = max(float(round(max_pv_bound / 60.0, 0)), 5.0)
            ess_step = max(float(round(max_ess_bound / 60.0, 0)), 10.0)
            pcs_step = max(float(round(max_pcs_bound / 50.0, 0)), 5.0)

            s1, s2, s3, s4, s5 = st.columns(5)
            with s1:
                sim_pv_kwp = st.slider(
                    bi(lg, "Target PV (kWp)", "Puissance PV (kWc)", "قدرة الألواح (kWp)"),
                    min_value=0.0,
                    max_value=max_pv_bound,
                    value=def_pv,
                    step=pv_step,
                    key=f"sl_pv_{strat}_{ctx.site_label}",
                )
            with s2:
                sim_ess_kwh = st.slider(
                    bi(lg, "Battery Storage (kWh)", "Capacité BESS (kWh)", "سعة البطاريات (kWh)"),
                    min_value=0.0,
                    max_value=max_ess_bound,
                    value=def_ess,
                    step=ess_step,
                    key=f"sl_ess_{strat}_{ctx.site_label}",
                )
            with s3:
                sim_ess_kw = st.slider(
                    bi(lg, "Max PCS Power (kW)", "Puissance PCS (kW)", "قدرة عاكس البطارية (kW)"),
                    min_value=0.0,
                    max_value=max_pcs_bound,
                    value=def_pcs if sim_ess_kwh > 0 else 0.0,
                    step=pcs_step,
                    key=f"sl_pcs_{strat}_{ctx.site_label}",
                )
            with s4:
                sim_rte = st.slider(
                    bi(lg, "Round-Trip Eff. (%)", "Rendement A/R (%)", "كفاءة الشحن/التفريغ (%)"),
                    min_value=78,
                    max_value=97,
                    value=92,
                    step=1,
                )
            with s5:
                sim_min_soc = st.slider(
                    bi(lg, "Min SoC Reserve (%)", "Réserve SoC Min (%)", "الحد الأدنى للشحن (%)"),
                    min_value=5,
                    max_value=40,
                    value=15,
                    step=5,
                )

        sim_df = simulate_custom_sizing(
            df=ctx.df,
            baseline_pv_kwp=ctx.pv_capacity_kwp,
            target_pv_kwp=sim_pv_kwp,
            target_batt_kwh=sim_ess_kwh,
            target_batt_kw=sim_ess_kw,
            roundtrip_eff=sim_rte / 100.0,
            min_soc_pct=float(sim_min_soc),
        )
        sim_kpis = compute_executive_kpis(
            df=sim_df,
            pv_capacity_kwp=sim_pv_kwp,
            battery_capacity_kwh=sim_ess_kwh,
            tariff=ctx.tariff,
        )
        bk = ctx.kpis
        sym = ctx.tariff.symbol

        d1, d2, d3, d4 = st.columns(4)
        d1.metric(
            bi(lg, "Proposed Self-Sufficiency", "Autonomie Proposée", "الاكتفاء الذاتي المقترح"),
            f"{sim_kpis['self_sufficiency_pct']:.1f} %",
            delta=f"{sim_kpis['self_sufficiency_pct'] - bk['self_sufficiency_pct']:+.1f}% vs Baseline",
        )
        imp_delta_pct = (
            100.0 * (sim_kpis["grid_import_kwh"] - bk["grid_import_kwh"]) / max(bk["grid_import_kwh"], 1.0)
        )
        d2.metric(
            bi(lg, "Proposed Grid Import", "Import Réseau Proposé", "استيراد الشبكة المقترح"),
            f"{format_compact_number(sim_kpis['grid_import_kwh'], 1)} kWh",
            delta=f"{imp_delta_pct:+.1f}% vs Baseline",
            delta_color="inverse",
        )
        d3.metric(
            bi(lg, "Proposed Net Grid Peak", "Pointe Réseau Proposée", "ذروة الشبكة المقترحة"),
            f"{sim_kpis['net_grid_peak_kw']:,.1f} kW",
            delta=f"{sim_kpis['net_grid_peak_kw'] - bk['net_grid_peak_kw']:+.1f} kW vs Baseline",
            delta_color="inverse",
        )
        d4.metric(
            bi(lg, "Proposed Window Savings", "Économies Période", "الوفورات المالية المقترحة"),
            f"{format_compact_number(sim_kpis['net_savings'], 1)} {sym}",
            delta=f"{sim_kpis['net_savings'] - bk['net_savings']:+,.0f} {sym}",
        )

        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "7-Day Operational Dispatch Comparison (Baseline vs. Proposed Sizing)",
                    "Comparaison Opérationnelle sur 7 Jours (Référence vs Proposé)",
                    "مقارنة التشغيل على مدى 7 أيام (الوضع المرجعي مقابل التصميم المقترح)",
                )
            )
            st.plotly_chart(chart_battery_dispatch_comparison(ctx.df, sim_df), width="stretch")
