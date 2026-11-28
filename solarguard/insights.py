"""Data-driven automated insight synthesizer and 'Ask About Data' telemetry Q&A engine."""

from __future__ import annotations

from typing import Any

import pandas as pd

from solarguard.config import TariffScheme, bi
from solarguard.tokens import format_compact_number


def compute_automated_insights(
    kpis: dict[str, Any],
    wh_stats: dict[str, Any],
    bar_stats: dict[str, Any],
    currency_symbol: str,
    lang: str = "en",
) -> list[dict[str, str]]:
    """Compute structured, 100% data-derived insights from the active telemetry window."""
    peak_hr = wh_stats["peak_hour_label"]
    peak_day = wh_stats["peak_weekday"]
    peak_kw = wh_stats["peak_kw"]
    after_18 = wh_stats["after_18_share_pct"]

    max_ts = bar_stats["max_ts_label"]
    max_val = format_compact_number(bar_stats["max_val"], 1)
    bar_unit = bar_stats["unit"]
    pct_mean = bar_stats["max_pct_vs_mean"]
    z3_cnt = bar_stats["hourly_z3_count"]

    autarky = kpis["self_sufficiency_pct"]
    pr_val = kpis["performance_ratio_pct"]
    shaved_kw = kpis["peak_shaving_kw"]
    sav_str = format_compact_number(kpis["net_savings"], 1)
    co2_t = kpis["co2_avoided_tons"]

    insights: list[dict[str, str]] = [
        {
            "tag": bi(lang, "PEAK & EVENING LOAD", "POINTE & SOIRÉE", "ذروة الحمل والمساء"),
            "tone": "lime",
            "text": bi(
                lang,
                f"Demand peaks on {peak_day} around {peak_hr} ({peak_kw:,.1f} kW avg), while {after_18:.1f}% of total energy occurs after 18:00.",
                f"La demande culmine le {peak_day} vers {peak_hr} ({peak_kw:,.1f} kW moy.), avec {after_18:.1f}% de l'énergie consommée après 18h00.",
                f"تبلغ ذروة الطلب يوم {peak_day} عند الساعة {peak_hr} ({peak_kw:,.1f} kW)، مع استهلاك {after_18:.1f}% من الطاقة بعد الساعة 18:00.",
            ),
        },
        {
            "tag": bi(lang, "MAX SPIKE & Z-SCORE", "RECORD & Z-SCORE", "أعلى قمة والشذوذ الإحصائي"),
            "tone": "alert" if z3_cnt > 0 else "lime",
            "text": bi(
                lang,
                f"Highest interval reached {max_val} {bar_unit} on {max_ts} ({pct_mean:+.1f}% vs period mean); {z3_cnt} hourly points exceeded |z| > 3.0.",
                f"Le pic maximal atteint {max_val} {bar_unit} le {max_ts} ({pct_mean:+.1f}% vs moyenne) ; {z3_cnt} heures dépassent |z| > 3,0.",
                f"سُجلت أعلى قيمة بمقدار {max_val} {bar_unit} في {max_ts} ({pct_mean:+.1f}% عن المتوسط)؛ مع رصد {z3_cnt} ساعات تتجاوز |z| > 3.0.",
            ),
        },
        {
            "tag": bi(lang, "CLEAN AUTARKY & ROI", "AUTONOMIE & GAIN", "الاكتفاء الذاتي والعائد"),
            "tone": "lime",
            "text": bi(
                lang,
                f"On-site PV+ESS covers {autarky:.1f}% of demand (PR {pr_val:.1f}%), shaving {shaved_kw:.1f} kW off grid peak and saving {sav_str} {currency_symbol} ({co2_t:,.1f} tCO₂e avoided).",
                f"Le système PV+BESS couvre {autarky:.1f}% de la charge (PR {pr_val:.1f}%), écrêtant {shaved_kw:.1f} kW et économisant {sav_str} {currency_symbol} ({co2_t:,.1f} tCO₂e évitées).",
                f"يغطي النظام الشمسي والبطاريات {autarky:.1f}% من الطلب (معامل الأداء {pr_val:.1f}%)، مقلصاً الذروة بمقدار {shaved_kw:.1f} kW وموفراً {sav_str} {currency_symbol} ({co2_t:,.1f} طن CO₂).",
            ),
        },
    ]
    return insights


def get_suggested_questions(lang: str = "en") -> list[str]:
    """Return quick-select telemetry questions for the 'Ask About Data' panel."""
    return [
        bi(
            lang,
            "When is peak demand and what is the after-18:00 share?",
            "Quand survient la pointe et quelle est la part après 18h00 ?",
            "متى تحدث ذروة الطلب وما نسبة الاستهلاك بعد الساعة 18:00؟",
        ),
        bi(
            lang,
            "Are there any z-score > 3 anomalies or extreme spikes?",
            "Y a-t-il des anomalies z-score > 3 ou des pics extrêmes ?",
            "هل توجد شذوذات إحصائية (z-score > 3) أو قمم استثنائية؟",
        ),
        bi(
            lang,
            "Compare PV + Battery ESS vs Grid-Only scenario",
            "Comparer le scénario PV + Batterie face au Réseau seul",
            "قارن سيناريو الطاقة الشمسية والبطاريات مقابل الاعتماد على الشبكة فقط",
        ),
        bi(
            lang,
            "What are the LCOE, payback, and net bill savings?",
            "Quels sont le LCOE, le temps de retour et les économies ?",
            "ما هي التكلفة المستوية للطاقة (LCOE) وفترة الاسترداد وصافي الوفر؟",
        ),
    ]


def answer_data_question(
    question: str,
    df: pd.DataFrame,
    kpis: dict[str, Any],
    wh_stats: dict[str, Any],
    bar_stats: dict[str, Any],
    scenarios_df: pd.DataFrame,
    tariff: TariffScheme,
    lang: str = "en",
) -> str:
    """Answer natural-language questions directly from live telemetry & scenario tables."""
    q = (question or "").strip().lower()
    sym = tariff.symbol

    if not q:
        q = "peak"

    if any(tok in q for tok in ("18:00", "18h", "18", "peak", "pointe", "ذروة", "مساء", "hour", "weekday")):
        return bi(
            lang,
            f"**Peak & Diurnal Profile:** Facility load peaks at **{kpis['peak_load_kw']:,.1f} kW** "
            f"(net grid peak **{kpis['net_grid_peak_kw']:,.1f} kW**, shaving **{kpis['peak_shaving_kw']:,.1f} kW**). "
            f"The highest mean weekday×hour cell is **{wh_stats['peak_weekday']} at {wh_stats['peak_cell_hour_label']}** "
            f"(**{wh_stats['peak_kw']:,.1f} kW**), and **{wh_stats['after_18_share_pct']:.1f}%** of total demand occurs after **18:00**.",
            f"**Profil de Pointe & Soirée :** La pointe atteint **{kpis['peak_load_kw']:,.1f} kW** "
            f"(pointe réseau nette **{kpis['net_grid_peak_kw']:,.1f} kW**, soit **-{kpis['peak_shaving_kw']:,.1f} kW** écrêtés). "
            f"Le créneau moyen maximal est **{wh_stats['peak_weekday']} à {wh_stats['peak_cell_hour_label']}** (**{wh_stats['peak_kw']:,.1f} kW**), "
            f"et **{wh_stats['after_18_share_pct']:.1f}%** de la demande a lieu après **18h00**.",
            f"**تحليل الذروة والمساء:** تبلغ الذروة القصوى **{kpis['peak_load_kw']:,.1f} kW** "
            f"(صافي ذروة الشبكة **{kpis['net_grid_peak_kw']:,.1f} kW** بتقليص **{kpis['peak_shaving_kw']:,.1f} kW**). "
            f"أعلى متوسط ساعي يقع يوم **{wh_stats['peak_weekday']} عند {wh_stats['peak_cell_hour_label']}** (**{wh_stats['peak_kw']:,.1f} kW**)، "
            f"وتشكل الفترة بعد **18:00** نسبة **{wh_stats['after_18_share_pct']:.1f}%** من إجمالي الطلب.",
        )

    if any(tok in q for tok in ("z-score", "z>", "anomal", "spike", "outlier", "pic", "شذوذ", "قمم")):
        return bi(
            lang,
            f"**Statistical Outlier Scan (`|z| > 3.0`):** Detected **{bar_stats['hourly_z3_count']} hourly outliers** "
            f"across **{len(df):,} hours** (**{bar_stats['anomaly_count']} aggregated intervals** flagged). "
            f"The maximum bar occurred on **{bar_stats['max_ts_label']}** at **{bar_stats['max_val']:,.1f} {bar_stats['unit']}** "
            f"(**{bar_stats['max_pct_vs_mean']:+.1f}%** vs period mean, **{bar_stats['max_pct_vs_prev']:+.1f}%** vs prior step).",
            f"**Détection d'Outliers (`|z| > 3,0`) :** **{bar_stats['hourly_z3_count']} heures atypiques** détectées "
            f"sur **{len(df):,} heures** (**{bar_stats['anomaly_count']} intervalles agrégés**). "
            f"Le record est atteint le **{bar_stats['max_ts_label']}** à **{bar_stats['max_val']:,.1f} {bar_stats['unit']}** "
            f"(**{bar_stats['max_pct_vs_mean']:+.1f}%** vs moyenne).",
            f"**فحص القيم المتطرفة (`|z| > 3.0`):** تم رصد **{bar_stats['hourly_z3_count']} ساعة شاذة** "
            f"من أصل **{len(df):,} ساعة** (**{bar_stats['anomaly_count']} فترة مجمعة**). "
            f"سُجلت القمة الأعلى في **{bar_stats['max_ts_label']}** بقيمة **{bar_stats['max_val']:,.1f} {bar_stats['unit']}** "
            f"(**{bar_stats['max_pct_vs_mean']:+.1f}%** مقارنة بالمتوسط).",
        )

    if any(
        tok in q
        for tok in (
            "scenario",
            "scénario",
            "grid-only",
            "battery",
            "batterie",
            "compare",
            "قارن",
            "سيناريو",
            "بطاري",
        )
    ):
        grid_row = scenarios_df.iloc[0]
        pv_row = scenarios_df.iloc[1]
        hyb_row = scenarios_df.iloc[2]
        return bi(
            lang,
            f"**Scenario Benchmark:**\n"
            f"- **Grid-Only:** Bill **{grid_row['Period Bill']:,.0f} {sym}** | Peak **{grid_row['Peak Grid (kW)']:,.1f} kW** | Autarky **0.0%**\n"
            f"- **PV-Only ({pv_row['PV (kWp)']:,.0f} kWp):** Bill **{pv_row['Period Bill']:,.0f} {sym}** (**-{pv_row['Savings (%)']:.1f}%**) | Autarky **{pv_row['Self-Sufficiency (%)']:.1f}%**\n"
            f"- **PV + Battery ({hyb_row['PV (kWp)']:,.0f} kWp + {hyb_row['Battery (kWh)']:,.0f} kWh):** Bill **{hyb_row['Period Bill']:,.0f} {sym}** (**-{hyb_row['Savings (%)']:.1f}%**) | Autarky **{hyb_row['Self-Sufficiency (%)']:.1f}%** | Payback **{hyb_row['Payback (yr)']} yrs**.",
            f"**Comparatif des Scénarios :**\n"
            f"- **Réseau Seul :** Facture **{grid_row['Period Bill']:,.0f} {sym}** | Pointe **{grid_row['Peak Grid (kW)']:,.1f} kW**\n"
            f"- **PV Seul ({pv_row['PV (kWp)']:,.0f} kWc) :** Facture **{pv_row['Period Bill']:,.0f} {sym}** (**-{pv_row['Savings (%)']:.1f}%**) | Autonomie **{pv_row['Self-Sufficiency (%)']:.1f}%**\n"
            f"- **PV + Batterie ({hyb_row['PV (kWp)']:,.0f} kWc + {hyb_row['Battery (kWh)']:,.0f} kWh) :** Facture **{hyb_row['Period Bill']:,.0f} {sym}** (**-{hyb_row['Savings (%)']:.1f}%**) | Autonomie **{hyb_row['Self-Sufficiency (%)']:.1f}%** | Retour **{hyb_row['Payback (yr)']} ans**.",
            f"**مقارنة السيناريوهات:**\n"
            f"- **الشبكة فقط:** الفاتورة **{grid_row['Period Bill']:,.0f} {sym}** | الذروة **{grid_row['Peak Grid (kW)']:,.1f} kW**\n"
            f"- **الألواح فقط ({pv_row['PV (kWp)']:,.0f} kWp):** الفاتورة **{pv_row['Period Bill']:,.0f} {sym}** (**-{pv_row['Savings (%)']:.1f}%**) | الاكتفاء **{pv_row['Self-Sufficiency (%)']:.1f}%**\n"
            f"- **الألواح + البطاريات ({hyb_row['PV (kWp)']:,.0f} kWp + {hyb_row['Battery (kWh)']:,.0f} kWh):** الفاتورة **{hyb_row['Period Bill']:,.0f} {sym}** (**-{hyb_row['Savings (%)']:.1f}%**) | الاكتفاء **{hyb_row['Self-Sufficiency (%)']:.1f}%** | الاسترداد **{hyb_row['Payback (yr)']} سنة**.",
        )

    if any(
        tok in q
        for tok in (
            "lcoe",
            "payback",
            "roi",
            "saving",
            "bill",
            "cost",
            "retour",
            "économ",
            "تكلفة",
            "استرداد",
            "وفر",
        )
    ):
        hyb_row = scenarios_df.iloc[2]
        return bi(
            lang,
            f"**Financial & LCOE Summary:** Active window net savings reach **{kpis['net_savings']:,.0f} {sym}** "
            f"(**{kpis['savings_pct']:+.1f}%** vs baseline bill of **{kpis['baseline_bill']:,.0f} {sym}**). "
            f"Hybrid LCOE is **{hyb_row['Hybrid LCOE']:.2f} {sym}/kWh** (vs peak grid tariff **{tariff.peak_rate} {sym}/kWh**) "
            f"with simple payback of **{hyb_row['Payback (yr)']} yrs**.",
            f"**Synthèse Financière & LCOE :** Les économies nettes atteignent **{kpis['net_savings']:,.0f} {sym}** "
            f"(**{kpis['savings_pct']:+.1f}%** vs facture réseau de **{kpis['baseline_bill']:,.0f} {sym}**). "
            f"Le LCOE hybride est de **{hyb_row['Hybrid LCOE']:.2f} {sym}/kWh** (contre **{tariff.peak_rate} {sym}/kWh** en pointe) "
            f"avec un temps de retour simple de **{hyb_row['Payback (yr)']} ans**.",
            f"**الملخص المالي و LCOE:** يبلغ صافي الوفر **{kpis['net_savings']:,.0f} {sym}** "
            f"(**{kpis['savings_pct']:+.1f}%** مقارنة بفاتورة مرجعية قدرها **{kpis['baseline_bill']:,.0f} {sym}**). "
            f"تبلغ التكلفة المستوية الهجينة **{hyb_row['Hybrid LCOE']:.2f} {sym}/kWh** مقابل تعريفة الذروة **{tariff.peak_rate} {sym}/kWh** "
            f"مع فترة استرداد **{hyb_row['Payback (yr)']} سنة**.",
        )

    return bi(
        lang,
        f"**Active Telemetry Snapshot ({kpis['hours']:,}h):** Solar PV delivered **{kpis['total_pv_kwh']:,.0f} kWh** "
        f"(PR **{kpis['performance_ratio_pct']:.1f}%**, CF **{kpis['capacity_factor_pct']:.1f}%**) against facility demand of "
        f"**{kpis['total_load_kwh']:,.0f} kWh** (Load Factor **{kpis['load_factor_pct']:.1f}%**). "
        f"Self-sufficiency is **{kpis['self_sufficiency_pct']:.1f}%** with **{kpis['co2_avoided_tons']:,.1f} tCO₂e** avoided.",
        f"**Synthèse Active ({kpis['hours']:,}h) :** Production PV **{kpis['total_pv_kwh']:,.0f} kWh** "
        f"(PR **{kpis['performance_ratio_pct']:.1f}%**, FC **{kpis['capacity_factor_pct']:.1f}%**) pour une demande de "
        f"**{kpis['total_load_kwh']:,.0f} kWh**. Autonomie **{kpis['self_sufficiency_pct']:.1f}%** et **{kpis['co2_avoided_tons']:,.1f} tCO₂e** évitées.",
        f"**ملخص القياسات النشطة ({kpis['hours']:,} ساعة):** أنتجت الألواح **{kpis['total_pv_kwh']:,.0f} kWh** "
        f"(معامل الأداء **{kpis['performance_ratio_pct']:.1f}%**) مقابل استهلاك كلي **{kpis['total_load_kwh']:,.0f} kWh**، "
        f"بنسبة اكتفاء ذاتي **{kpis['self_sufficiency_pct']:.1f}%** وتجنب **{kpis['co2_avoided_tons']:,.1f} طن CO₂**.",
    )
