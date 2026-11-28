"""Page 1: Executive Obsidian-Lime Energy Overview, Signal Ledger, Insights & Solar Atlas."""

from __future__ import annotations

import streamlit as st

from solarguard.analytics import resample_energy_frame
from solarguard.charts import (
    chart_algeria_solar_map,
    chart_energy_balance_timeline,
    chart_energy_breakdown_donut,
    chart_energy_sankey,
    chart_highlighted_energy_bars,
    chart_weekday_hour_heatmap,
)
from solarguard.config import WILAYAS_CATALOG, bi, wilaya_display_name, wilaya_zone_name
from solarguard.insights import (
    answer_data_question,
    compute_automated_insights,
    get_suggested_questions,
)
from solarguard.ui import (
    CATEGORY_CHANNEL_LABELS,
    AppContext,
    cached_bar_series,
    cached_scenario_comparison,
    cached_weekday_hour_heatmap,
    render_heatmap_stat_pills,
    render_insight_card,
    render_page_banner,
    render_section_header,
    render_signal_ledger,
)
from solarguard.ui.tokens import format_compact_number, format_energy_auto


def _fmt_pct_delta(val: float, lang: str, suffix_en: str = "vs prior") -> str:
    """Format signed delta so Streamlit renders Up (lime) or Down (coral-red) badge."""
    adj = val if abs(val) >= 0.05 else 0.1
    lbl = bi(lang, suffix_en, "vs préc.", "مقابل السابق")
    return f"{adj:+.1f}% {lbl}"


def _fmt_pts_delta(val: float, lang: str) -> str:
    """Format percentage-point delta with explicit sign."""
    adj = val if abs(val) >= 0.05 else 0.1
    lbl = bi(lang, "pts vs prior", "pts vs préc.", "نقطة مقابل السابق")
    return f"{adj:+.1f} {lbl}"


def render_overview_page(ctx: AppContext) -> None:
    """Render Executive Overview with Obsidian-Lime KPI cards, Spotlight Bars, Donut+Ledger, Heatmap & Insights."""
    lg = ctx.lang
    render_page_banner(
        ctx,
        page_title=bi(
            lg,
            "Executive Energy Overview & Solar Atlas",
            "Vue Exécutive & Bilan Énergétique",
            "النظرة التنفيذية الشاملة والأطلس الشمسي",
        ),
        subtitle=bi(
            lg,
            "Real-time synthesis of solar PV yield, facility load, battery ESS dispatch, tariff savings, and carbon offset.",
            "Synthèse de la production PV, consommation électrique, stockage BESS, économies tarifaires et impact carbone.",
            "ملخص متكامل لإنتاج الطاقة الشمسية، استهلاك المنشأة، تفريغ البطاريات، وفورات الفاتورة وخفض الانبعاثات الكربونية.",
        ),
    )

    k = ctx.kpis
    pd_d = ctx.period_deltas
    sym = ctx.tariff.symbol

    pv_num, pv_unit = format_energy_auto(k["total_pv_kwh"])
    ld_num, ld_unit = format_energy_auto(k["total_load_kwh"])
    sav_num = format_compact_number(k["net_savings"], 1)
    co2_num = format_compact_number(k["co2_avoided_tons"], 1)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.metric(
            label=bi(lg, "PV AC Yield", "Production PV AC", "إنتاج الطاقة الشمسية"),
            value=f"{pv_num} {pv_unit}",
            delta=_fmt_pct_delta(pd_d.get("pv", 0.0), lg),
            chart_data=k["spark_pv"],
            chart_type="area",
            help=bi(
                lg,
                f"Total AC solar energy delivered ({k['annualized_specific_yield']:,.0f} kWh/kWp/yr specific yield). Delta compares rate vs preceding window.",
                f"Énergie solaire AC délivrée ({k['annualized_specific_yield']:,.0f} kWh/kWc/an). Variation vs période précédente.",
                f"إجمالي الطاقة الشمسية المتناوبة المنتجة ({k['annualized_specific_yield']:,.0f} kWh/kWp/سنة). التغير مقارنة بالفترة السابقة.",
            ),
        )
    with c2:
        st.metric(
            label=bi(lg, "Facility Demand", "Demande du Site", "إجمالي طلب المنشأة"),
            value=f"{ld_num} {ld_unit}",
            delta=_fmt_pct_delta(pd_d.get("load", 0.0), lg),
            chart_data=k["spark_load"],
            chart_type="line",
            help=bi(
                lg,
                f"Total active facility load (Peak demand: {k['peak_load_kw']:,.1f} kW, Load Factor: {k['load_factor_pct']:.1f}%).",
                f"Consommation active totale du site (Pointe : {k['peak_load_kw']:,.1f} kW, Facteur de charge : {k['load_factor_pct']:.1f}%).",
                f"إجمالي الاستهلاك الكهربائي للمنشأة (الذروة: {k['peak_load_kw']:,.1f} kW، معامل الحمل: {k['load_factor_pct']:.1f}%).",
            ),
        )
    with c3:
        st.metric(
            label=bi(lg, "Self-Sufficiency", "Autonomie Site", "نسبة الاكتفاء الذاتي"),
            value=f"{k['self_sufficiency_pct']:.1f} %",
            delta=_fmt_pts_delta(pd_d.get("autarky", 0.0), lg),
            chart_data=k["spark_autarky"],
            chart_type="area",
            help=bi(
                lg,
                f"Share of facility demand covered by PV + Battery ESS ({k['self_consumption_pct']:.1f}% of PV self-consumed on site).",
                f"Part de la demande couverte par PV + BESS ({k['self_consumption_pct']:.1f}% du PV autoconsommé sur site).",
                f"نسبة تغطية الطلب محلياً من الألواح والبطاريات ({k['self_consumption_pct']:.1f}% استهلاك ذاتي).",
            ),
        )
    with c4:
        st.metric(
            label=bi(lg, "Performance Ratio", "Performance Ratio", "معامل الأداء (PR)"),
            value=f"{k['performance_ratio_pct']:.1f} %",
            delta=_fmt_pts_delta(pd_d.get("pr", 0.0), lg),
            chart_data=k["spark_pr"],
            chart_type="line",
            help=bi(
                lg,
                f"IEC 61724 Performance Ratio vs plane-of-array insolation (Capacity Factor: {k['capacity_factor_pct']:.1f}%).",
                f"Ratio de performance IEC 61724 par rapport à l'irradiation POA (Facteur de capacité : {k['capacity_factor_pct']:.1f}%).",
                f"معامل الأداء وفق معيار IEC 61724 (معامل السعة: {k['capacity_factor_pct']:.1f}%).",
            ),
        )
    with c5:
        st.metric(
            label=bi(lg, "Net Bill Savings", "Économie Facture", "صافي وفر الفاتورة"),
            value=f"{sav_num} {sym}",
            delta=_fmt_pct_delta(pd_d.get("savings", 0.0), lg),
            chart_data=k["spark_savings"],
            chart_type="area",
            help=bi(
                lg,
                f"Reconciled energy & demand-charge bill savings ({k['savings_pct']:+.1f}% vs Grid-Only baseline bill).",
                f"Économies nettes sur la facture électrique ({k['savings_pct']:+.1f}% vs facture réseau seul).",
                f"صافي الوفر المحقق في الفاتورة ({k['savings_pct']:+.1f}% مقارنة بالشبكة فقط).",
            ),
        )
    with c6:
        st.metric(
            label=bi(lg, "CO₂ Avoided", "CO₂ Évité", "انبعاثات CO₂ المتجنبة"),
            value=f"{co2_num} t CO₂",
            delta=_fmt_pct_delta(pd_d.get("co2", 0.0), lg),
            chart_data=k["spark_co2"],
            chart_type="area",
            help=bi(
                lg,
                f"Avoided grid emissions at 0.548 kg CO₂/kWh (equivalent to {k['equiv_trees']:,.0f} mature trees).",
                f"Émissions évitées à 0,548 kg CO₂/kWh (équivalent à {k['equiv_trees']:,.0f} arbres).",
                f"الانبعاثات المتجنبة بمعامل 0.548 كغ CO₂/kWh (ما يعادل {k['equiv_trees']:,.0f} شجرة).",
            ),
        )

    # =========================================================================
    # ROW 2: MAIN SPOTLIGHT BAR CHART (Daily/Weekly/Monthly + z>3) | DONUT + LEDGER
    # =========================================================================
    col_main, col_side = st.columns([0.64, 0.36])

    cat_tuple = CATEGORY_CHANNEL_LABELS.get(ctx.active_category, CATEGORY_CHANNEL_LABELS["load_kw"])
    cat_label = bi(lg, cat_tuple[0], cat_tuple[1], cat_tuple[2])

    with col_main:
        with st.container(border=True):
            hdr_col, ctrl_col = st.columns([0.56, 0.44], vertical_alignment="center")
            with hdr_col:
                render_section_header(
                    bi(
                        lg,
                        f"Energy Spotlight & Outlier Telemetry — {cat_label}",
                        f"Série Énergétique & Outliers — {cat_label}",
                        f"مخطط الطاقة البارز وكشف القيم المتطرفة — {cat_label}",
                    )
                )
            with ctrl_col:
                freq_labels = {
                    "1D": bi(lg, "Daily", "Jour", "يومي"),
                    "1W": bi(lg, "Weekly", "Semaine", "أسبوعي"),
                    "ME": bi(lg, "Monthly", "Mois", "شهري"),
                    "1h": bi(lg, "Hourly", "Horaire", "ساعي"),
                }
                freq_keys = list(freq_labels.keys())
                default_idx = (
                    freq_keys.index(ctx.default_granularity) if ctx.default_granularity in freq_keys else 0
                )
                sel_freq = st.radio(
                    "Granularity",
                    options=freq_keys,
                    index=default_idx,
                    format_func=lambda x: freq_labels[x],
                    horizontal=True,
                    key="ov_freq_radio",
                    label_visibility="collapsed",
                )

            bar_stats = cached_bar_series(ctx.df, ctx.active_category, sel_freq)
            st.caption(
                bi(
                    lg,
                    f"Lime Bar = Peak Interval (**{bar_stats['max_ts_label']}** • **{format_compact_number(bar_stats['max_val'], 1)} {bar_stats['unit']}**, "
                    f"**{bar_stats['max_pct_vs_mean']:+.1f}%** vs mean) • Coral Diamonds = **|z-score| > 3** outliers (**{bar_stats['hourly_z3_count']}h** detected).",
                    f"Barre Lime = Intervalle Record (**{bar_stats['max_ts_label']}** • **{format_compact_number(bar_stats['max_val'], 1)} {bar_stats['unit']}**, "
                    f"**{bar_stats['max_pct_vs_mean']:+.1f}%** vs moy.) • Losanges Corail = outliers **|z-score| > 3** (**{bar_stats['hourly_z3_count']}h**).",
                    f"العمود الليموني = أعلى فترة (**{bar_stats['max_ts_label']}** • **{format_compact_number(bar_stats['max_val'], 1)} {bar_stats['unit']}**، "
                    f"**{bar_stats['max_pct_vs_mean']:+.1f}%** عن المتوسط) • المعينات الحمراء = شذوذات **|z| > 3** (**{bar_stats['hourly_z3_count']} ساعة**).",
                )
            )

            tab_spot, tab_bal = st.tabs(
                [
                    bi(
                        lg,
                        "📊 Peak Spotlight & z>3 Outliers",
                        "📊 Pic & Outliers z>3",
                        "📊 إبراز القمة والشذوذ z>3",
                    ),
                    bi(
                        lg,
                        "⚡ Multi-Channel Dispatch & SoC",
                        "⚡ Bilan Multi-Flux & SoC",
                        "⚡ توازن الطاقة وحالة البطارية",
                    ),
                ]
            )
            with tab_spot:
                st.plotly_chart(
                    chart_highlighted_energy_bars(bar_stats, series_title=cat_label),
                    width="stretch",
                )
            with tab_bal:
                agg_df = resample_energy_frame(ctx.df, sel_freq)
                st.plotly_chart(chart_energy_balance_timeline(agg_df, sel_freq), width="stretch")

    with col_side:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Supply Breakdown & Signal Ledger",
                    "Mix d'Alimentation & Signal Ledger",
                    "توزيع التغذية وسجل المؤشرات الهندسية",
                )
            )
            st.plotly_chart(chart_energy_breakdown_donut(k, lang=lg), width="stretch")
            render_signal_ledger(k, lang=lg)

    # =========================================================================
    # ROW 3: WEEKDAY x HOUR HEATMAP | AUTO-GENERATED INSIGHTS + ASK ABOUT DATA
    # =========================================================================
    wh_stats = cached_weekday_hour_heatmap(ctx.df, metric_col="load_kw")
    col_hm, col_ins = st.columns([0.55, 0.45])

    with col_hm:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Weekday × Hour Demand Matrix & Evening Share",
                    "Matrice Jour × Heure & Part Soirée (>18h00)",
                    "مصفوفة أيام الأسبوع × الساعات وحصة المساء (>18:00)",
                )
            )
            render_heatmap_stat_pills(wh_stats, lang=lg)
            st.plotly_chart(chart_weekday_hour_heatmap(wh_stats, unit="kW"), width="stretch")

    with col_ins:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Automated Telemetry Insights & Ask About Data",
                    "Insights Calculés & Interroger les Données",
                    "الاستنتاجات الآلية المحسوبة واستعلام البيانات",
                )
            )
            insights = compute_automated_insights(
                kpis=k,
                wh_stats=wh_stats,
                bar_stats=bar_stats,
                currency_symbol=sym,
                lang=lg,
            )
            render_insight_card(insights)

            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            suggested_qs = get_suggested_questions(lg)
            q_col1, q_col2 = st.columns([0.56, 0.44])
            with q_col1:
                picked_q = st.selectbox(
                    bi(lg, "Ask About Data", "Question Rapide", "سؤال تحليلي سريع"),
                    options=suggested_qs,
                    key="ov_ask_preset",
                )
            with q_col2:
                custom_q = st.text_input(
                    bi(lg, "Or type a custom query", "Ou question libre", "أو اكتب سؤالاً مخصصاً"),
                    value="",
                    placeholder=bi(
                        lg, "e.g. LCOE, z-score, after 18:00", "ex: LCOE, pointe 18h", "مثال: ذروة 18:00، التكلفة"
                    ),
                    key="ov_ask_custom",
                )

            active_q = custom_q.strip() if custom_q.strip() else picked_q
            scenarios_df = cached_scenario_comparison(
                df=ctx.df,
                pv_capacity_kwp=ctx.pv_capacity_kwp,
                battery_capacity_kwh=ctx.battery_capacity_kwh,
                battery_max_kw=ctx.battery_max_kw,
                tariff_key=ctx.tariff.key,
            )
            answer_md = answer_data_question(
                question=active_q,
                df=ctx.df,
                kpis=k,
                wh_stats=wh_stats,
                bar_stats=bar_stats,
                scenarios_df=scenarios_df,
                tariff=ctx.tariff,
                lang=lg,
            )
            st.info(answer_md)

    # =========================================================================
    # ROW 4: SOURCE-TO-SINK SANKEY & ALGERIA 12-WILAYA SOLAR ATLAS
    # =========================================================================
    left_col, right_col = st.columns([0.52, 0.48])

    with left_col:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Source-to-Sink Energy Flow Diagram",
                    "Flux Énergétiques Source-à-Charge (Sankey)",
                    "مخطط تدفق الطاقة من المصادر إلى الأحمال (Sankey)",
                )
            )
            st.caption(
                bi(
                    lg,
                    "Conservation breakdown from Solar PV & Utility Grid to Facility Load, Battery Cycling, and Export.",
                    "Répartition conservative des flux depuis le champ PV et le réseau vers la charge, la batterie et l'export.",
                    "التوزيع المتوازن لتدفقات الطاقة من الألواح الشمسية والشبكة نحو استهلاك المنشأة وتخزين البطاريات والتصدير.",
                )
            )
            st.plotly_chart(chart_energy_sankey(k), width="stretch")

    with right_col:
        with st.container(border=True):
            w_prof = WILAYAS_CATALOG.get(ctx.wilaya_key, WILAYAS_CATALOG["Oran"])
            w_disp = wilaya_display_name(w_prof, lg)
            z_disp = wilaya_zone_name(w_prof, lg)
            render_section_header(
                bi(
                    lg,
                    "Algeria Solar Resource Atlas (12 Wilayas)",
                    "Atlas Solaire Algérien (12 Wilayas)",
                    "الأطلس الشمسي الجزائري (12 ولاية مرجعية)",
                )
            )
            st.caption(
                bi(
                    lg,
                    f"Active Zone: **{w_disp}** ({z_disp}) • Optimal Tilt: **{w_prof.optimal_tilt_deg}° S** • Dust Risk: **{w_prof.soiling_risk}**",
                    f"Zone Active: **{w_disp}** ({z_disp}) • Inclinaison Optimale: **{w_prof.optimal_tilt_deg}° S** • Risque Poussière: **{w_prof.soiling_risk}**",
                    f"المنطقة النشطة: **{w_disp}** ({z_disp}) • زاوية الميل المثلى: **{w_prof.optimal_tilt_deg}° جنوباً** • خطر الغبار: **{w_prof.soiling_risk}**",
                )
            )
            st.plotly_chart(chart_algeria_solar_map(ctx.wilaya_key, lang=lg), width="stretch")
