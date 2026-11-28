"""Page 3: Electrical Load Profile, Weekday x Hour & Seasonal Heatmaps, LDC, ToU & FFT."""

from __future__ import annotations

import streamlit as st

from solarguard.analytics import compute_load_diagnostics
from solarguard.charts import (
    chart_diurnal_profiles,
    chart_fft_spectrum,
    chart_load_duration_curve,
    chart_load_heatmap,
    chart_tou_breakdown,
    chart_weekday_hour_heatmap,
)
from solarguard.config import bi
from solarguard.ui import (
    AppContext,
    cached_weekday_hour_heatmap,
    render_heatmap_stat_pills,
    render_page_banner,
    render_section_header,
)
from solarguard.ui.tokens import format_compact_number


def render_load_grid_page(ctx: AppContext) -> None:
    """Render Load Duration Curve, Weekday x Hour + Seasonal Heatmaps, Diurnal Bands, ToU & FFT."""
    lg = ctx.lang
    render_page_banner(
        ctx,
        page_title=bi(
            lg,
            "Electrical Load Profile & Grid Demand Audit",
            "Analyse de la Charge Électrique & Réseau",
            "تحليل منحنى الحمل الكهربائي وتدقيق الطلب من الشبكة",
        ),
        subtitle=bi(
            lg,
            "Load duration curve (LDC), weekday×hour & 24h×12 heatmaps, Algerian workweek/weekend diurnal bands, ToU energy mix & FFT cycles.",
            "Monotone de charge (LDC), matrices jour×heure et 24h×12, postes horaires Sonelgaz/ToU et spectre FFT.",
            "منحنى استمرارية الحمل (LDC)، الخرائط الحرارية الأسبوعية والموسمية، أنماط أيام العمل والعطلة الجزائرية، فترات التعريفة وطيف فورييه (FFT).",
        ),
    )

    k = ctx.kpis
    diag = compute_load_diagnostics(ctx.df)
    wh_stats = cached_weekday_hour_heatmap(ctx.df, metric_col="load_kw")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.metric(
            bi(lg, "Peak Facility Demand", "Pointe Appelée Site", "ذروة الطلب الإجمالية"),
            f"{format_compact_number(k['peak_load_kw'], 1)} kW",
            delta=f"+{format_compact_number(k['peak_apparent_kva'], 1)} kVA app.",
            help=bi(
                lg,
                "Maximum 1-hour active electrical demand recorded at the facility main busbar.",
                "Puissance active horaire maximale appelée sur le jeu de barres principal.",
                "أقصى طلب كهربائي ساعي مسجل على القضبان الرئيسية للمنشأة.",
            ),
        )
    with c2:
        st.metric(
            bi(lg, "Net Grid Peak", "Pointe Nette Réseau", "صافي ذروة الشبكة"),
            f"{format_compact_number(k['net_grid_peak_kw'], 1)} kW",
            delta=f"+{k['peak_shaving_kw']:,.1f} kW shaved",
            help=bi(
                lg,
                "Maximum power imported from Sonelgaz/utility grid after PV + Battery ESS peak shaving.",
                "Puissance maximale soutirée au réseau après écrêtement par PV + Batterie BESS.",
                "أقصى قدرة مستوردة من الشبكة بعد تقليص الذروة بواسطة الألواح والبطاريات.",
            ),
        )
    with c3:
        st.metric(
            bi(lg, "After-18:00 Share", "Part après 18h00", "حصة المساء (>18:00)"),
            f"{wh_stats['after_18_share_pct']:.1f} %",
            delta=f"Peak {wh_stats['peak_hour_label']}",
            delta_color="off",
            help=bi(
                lg,
                f"Share of total facility kWh consumed between 18:00 and 23:59 (Baseload P10: {k['baseload_p10_kw']:,.1f} kW).",
                f"Part de la consommation totale entre 18h00 et 23h59 (Talon P10 : {k['baseload_p10_kw']:,.1f} kW).",
                f"حصة الاستهلاك المسائي بين الساعة 18:00 ومنتصف الليل (الحمل القاعدي P10: {k['baseload_p10_kw']:,.1f} kW).",
            ),
        )
    with c4:
        st.metric(
            bi(lg, "Load Factor", "Facteur de Charge", "معامل الحمل الكهربائي"),
            f"{k['load_factor_pct']:.1f} %",
            delta=f"Avg {k['avg_load_kw']:,.1f} kW",
            delta_color="off",
            help=bi(
                lg,
                "Ratio of mean load to peak load; higher values indicate steadier equipment utilization.",
                "Rapport entre la puissance moyenne et la puissance de pointe.",
                "نسبة متوسط الحمل إلى ذروة الحمل؛ تعكس القيم الأعلى انتظام تشغيل المعدات.",
            ),
        )
    with c5:
        pf_val = k["avg_power_factor"]
        st.metric(
            bi(lg, "Mean Power Factor", "Facteur de Puissance", "متوسط معامل الاستطاعة"),
            f"{pf_val:.3f} cos φ",
            delta="+0.90 compliant" if pf_val >= 0.90 else "-0.90 penalty risk",
            help=bi(
                lg,
                "Mean cos φ across the billing period; Sonelgaz MT tariffs penalize cos φ below 0.90.",
                "Facteur de puissance cos φ moyen ; pénalité réactive Sonelgaz MT sous 0,90.",
                "متوسط معامل الاستطاعة cos φ؛ تطبق غرامات الطاقة الردية تحت عتبة 0.90.",
            ),
        )

    r1_left, r1_right = st.columns(2)
    with r1_left:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Load Intensity Matrix (Weekday × Hour / Seasonal)",
                    "Matrice Thermique de Charge (Jour × Heure / Saisonnière)",
                    "مصفوفة كثافة الحمل الكهربائي (الأسبوعية / الموسمية)",
                )
            )
            hm_tab1, hm_tab2 = st.tabs(
                [
                    bi(lg, "📅 Weekday × Hour", "📅 Jour × Heure", "📅 أيام الأسبوع × الساعات"),
                    bi(lg, "🌡️ 24h × Monthly", "🌡️ 24h × Mensuel", "🌡️ الساعات × الأشهر"),
                ]
            )
            with hm_tab1:
                render_heatmap_stat_pills(wh_stats, lang=lg)
                st.plotly_chart(chart_weekday_hour_heatmap(wh_stats, unit="kW"), width="stretch")
            with hm_tab2:
                st.plotly_chart(chart_load_heatmap(diag["heatmap_pivot"]), width="stretch")

    with r1_right:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Load Duration Curve (Gross Load vs. Net Grid)",
                    "Monotone de Puissance (Charge Brute vs Réseau)",
                    "منحنى استمرارية القدرة (الحمل الكلي مقابل صافي الشبكة)",
                )
            )
            st.caption(
                bi(
                    lg,
                    "Area between curves represents total clean on-site energy autonomy & peak demand reduction.",
                    "L'aire entre les deux courbes représente l'autonomie énergétique locale et l'écrêtement de pointe.",
                    "تمثل المساحة بين المنحنيين إجمالي التغطية الذاتية النظيفة وتقليص ذروة السحب من الشبكة.",
                )
            )
            st.plotly_chart(chart_load_duration_curve(diag["ldc_df"]), width="stretch")

    r2_left, r2_right = st.columns(2)
    with r2_left:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Diurnal Profiles: Workweek (Sun–Thu) vs. Weekend (Fri–Sat)",
                    "Profils Journaliers Ouvrés (Dim–Jeu) vs Week-end (Ven–Sam)",
                    "الأنماط اليومية: أيام العمل (الأحد–الخميس) مقابل عطلة نهاية الأسبوع (الجمعة–السبت)",
                )
            )
            st.caption(
                bi(
                    lg,
                    "Calibrated to Algerian workweek calendar with P10–P90 demand envelope and PV coincidence curve.",
                    "Calibré sur la semaine algérienne avec enveloppe P10–P90 et courbe moyenne de production PV.",
                    "معاير وفق أسبوع العمل الجزائري مع النطاق الاحتمالي P10–P90 ومنحنى التزامن الشمسي.",
                )
            )
            st.plotly_chart(chart_diurnal_profiles(diag["diurnal_df"]), width="stretch")

    with r2_right:
        with st.container(border=True):
            render_section_header(
                bi(
                    lg,
                    "Time-of-Use (ToU) Tariff Window Breakdown",
                    "Répartition par Poste Tarifaire (Creuse / Pleine / Pointe)",
                    "توزيع الطاقة حسب الفترات التعريفية (خارج الذروة / العادية / ذروة المساء)",
                )
            )
            st.caption(
                bi(
                    lg,
                    "Ordered chronologically from Off-Peak to Evening Peak to highlight storage peak-shaving dispatch.",
                    "Classé par poste tarifaire (Creuses → Pleines → Pointe soir) illustrant le délestage par batterie.",
                    "مرتبة زمنياً من ساعات الليل المخفضة إلى ذروة المساء لإبراز دور البطاريات في تخفيف الأحمال.",
                )
            )
            st.plotly_chart(chart_tou_breakdown(diag["tou_df"]), width="stretch")

    with st.container(border=True):
        render_section_header(
            bi(
                lg,
                "Fast Fourier Transform (FFT) Load Periodicity Spectrum",
                "Analyse Spectrale FFT des Cycles de Consommation",
                "التحليل الطيفي (FFT) لدورات وترددات الاستهلاك الكهربائي",
            )
        )
        st.caption(
            bi(
                lg,
                "Identifies dominant periodic operational cycles (12h semi-diurnal, 24h diurnal, 168h weekly).",
                "Identifie les cycles périodiques dominants (harmonique 12h, cycle journalier 24h, cycle hebdomadaire 168h).",
                "يكشف الدورات التشغيلية المتكررة المهيمنة (نصف اليومية 12 ساعة، اليومية 24 ساعة، والأسبوعية 168 ساعة).",
            )
        )
        st.plotly_chart(chart_fft_spectrum(diag["fft_df"]), width="stretch")
