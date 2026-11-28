"""Page 2: Solar PV Physics Loss Waterfall & SolarGuard AI Fault Diagnostics."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from solarguard.analytics import compute_pv_loss_waterfall
from solarguard.charts import (
    chart_anomaly_timeline,
    chart_irradiance_power_curve,
    chart_pv_waterfall,
)
from solarguard.config import bi
from solarguard.ui import AppContext, cached_detect_anomalies, render_page_banner, render_section_header
from solarguard.ui.tokens import format_compact_number


def render_pv_guard_page(ctx: AppContext) -> None:
    """Render IEC 61724 PV physics waterfall, POA power curve, and SolarGuard fault diagnostics."""
    lg = ctx.lang
    render_page_banner(
        ctx,
        page_title=bi(
            lg,
            "Solar PV Physics & SolarGuard AI Fault Diagnostics",
            "Performance Solaire PV & Diagnostic IA SolarGuard",
            "فيزياء الألواح الشمسية وتشخيص الأعطال بالذكاء الاصطناعي",
        ),
        subtitle=bi(
            lg,
            "IEC 61724 energy loss waterfall, irradiance-power thermal envelope, and hybrid ML + physics anomaly detection.",
            "Cascade des pertes IEC 61724, courbe d'irradiance/température et détection d'anomalies par IsolationForest.",
            "شلال الفواقد الطاقوية IEC 61724، منحنى الإشعاع والحرارة، وكشف الأعطال الهجين بالذكاء الاصطناعي والنماذج الفيزيائية.",
        ),
    )

    avg_rate = (ctx.tariff.shoulder_rate + ctx.tariff.peak_rate) * 0.5
    sym = ctx.tariff.symbol

    ctrl_left, ctrl_right = st.columns([0.70, 0.30], vertical_alignment="center")
    with ctrl_right:
        sens_pct = st.slider(
            bi(
                lg,
                "SolarGuard AI Sensitivity (%)",
                "Sensibilité IA SolarGuard (%)",
                "حساسية كاشف الأعطال الذكي (%)",
            ),
            min_value=1.0,
            max_value=6.0,
            value=2.5,
            step=0.5,
            help=bi(
                lg,
                "IsolationForest contamination rate combined with physical PV/Load residual thresholds.",
                "Taux de contamination IsolationForest combiné aux seuils physiques de résidus PV/Charge.",
                "معامل حساسية خوارزمية IsolationForest المدمج مع عتبات الانحراف الفيزيائي للألواح والأحمال.",
            ),
        )

    anom_res = cached_detect_anomalies(
        df=ctx.df,
        pv_kwp=ctx.pv_capacity_kwp,
        contamination=sens_pct / 100.0,
        avg_rate=avg_rate,
    )
    annotated_df = anom_res["annotated_df"]
    incidents_df = anom_res["incidents_df"]
    asum = anom_res["summary"]
    k = ctx.kpis

    with ctrl_left:
        st.caption(
            bi(
                lg,
                f"SolarGuard Status: **{asum['incident_count']} discrete operational incidents** detected across "
                f"**{asum['flagged_hours']} flagged hours** • Estimated recoverable PV + excess load value: "
                f"**{format_compact_number(asum['financial_impact'], 1)} {sym}**.",
                f"Statut SolarGuard : **{asum['incident_count']} incidents opérationnels** détectés sur "
                f"**{asum['flagged_hours']} heures** • Impact financier estimé : **{format_compact_number(asum['financial_impact'], 1)} {sym}**.",
                f"حالة المراقبة الذكية: تم رصد **{asum['incident_count']} حوادث تشغيلية** عبر "
                f"**{asum['flagged_hours']} ساعة** • الأثر المالي التقديري القابل للاسترجاع: **{format_compact_number(asum['financial_impact'], 1)} {sym}**.",
            )
        )

    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric(
            bi(lg, "POA Insolation", "Irradiation POA", "الإشعاع الساقط (POA)"),
            f"{format_compact_number(k['poa_kwh_m2'], 1)} kWh/m²",
            delta=f"+{k['performance_ratio_pct']:.1f}% PR",
            help=bi(
                lg,
                "Cumulative plane-of-array solar irradiation received by the tilted PV modules.",
                "Irradiation solaire cumulée reçue dans le plan des modules PV inclinés.",
                "إجمالي الإشعاع الشمسي التراكمي الساقط على مستوى الألواح المائلة.",
            ),
        )
    with m2:
        st.metric(
            bi(lg, "Specific Yield", "Productible Spécifique", "الإنتاجية النوعية"),
            f"{format_compact_number(k['specific_yield_kwh_kwp'], 1)} kWh/kWp",
            delta=f"+{k['annualized_specific_yield']:,.0f} kWh/kWp/yr",
            help=bi(
                lg,
                "AC energy generated per kWp of installed DC nameplate solar capacity.",
                "Énergie AC produite par kWc de puissance nominale installée.",
                "الطاقة المتناوبة المنتجة لكل كيلوواط ذروة من القدرة الشمسية المركبة.",
            ),
        )
    with m3:
        temp_diff = k["avg_cell_temp_day_c"] - 25.0
        st.metric(
            bi(lg, "Daytime Cell Temp", "Temp. Cellule Jour", "حرارة الخلية نهاراً"),
            f"{k['avg_cell_temp_day_c']:.1f} °C",
            delta=f"{temp_diff:+.1f} °C vs STC",
            delta_color="inverse",
            help=bi(
                lg,
                "Mean operating PV cell temperature during daylight hours relative to 25 °C STC.",
                "Température moyenne des cellules PV de jour par rapport à la référence STC (25 °C).",
                "متوسط درجة حرارة خلايا الألواح نهاراً مقارنة بظروف الاختبار القياسية (25 °C).",
            ),
        )
    with m4:
        st.metric(
            bi(lg, "Mean Soiling Loss", "Perte Encrassement", "متوسط فاقد الغبار"),
            f"{k['avg_soiling_pct']:.2f} %",
            delta=f"-{k['avg_soiling_pct']:.2f}% dust derate",
            help=bi(
                lg,
                "Optical transmittance loss due to Saharan dust & particulate accumulation on glass.",
                "Perte optique liée au dépôt de sable et poussières sur le vitrage PV.",
                "الفاقد البصري الناتج عن تراكم الغبار والرمال على سطح الألواح.",
            ),
        )
    with m5:
        st.metric(
            bi(lg, "Recoverable PV Faults", "Pertes PV Récupérables", "فاقد الأعطال القابل للاسترجاع"),
            f"{format_compact_number(asum['recoverable_pv_kwh'], 1)} kWh",
            delta=(
                f"-{asum['incident_count']} incidents"
                if asum["incident_count"] > 0
                else "+0 incidents"
            ),
            help=bi(
                lg,
                "Recoverable solar kWh lost during string dropouts, thermal clipping, or heavy soiling events.",
                "Énergie solaire récupérable perdue lors de coupures de chaînes ou d'encrassement sévère.",
                "الطاقة الشمسية القابلة للاسترجاع المفقودة بسبب انقطاع السلاسل أو الإشباع الحراري.",
            ),
        )

    has_active_pv = ctx.pv_capacity_kwp > 0 and k["total_pv_kwh"] > 0
    if has_active_pv:
        col_wf, col_sc = st.columns(2)
        with col_wf:
            with st.container(border=True):
                render_section_header(
                    bi(
                        lg,
                        "PV Energy Loss Waterfall (STC → Net AC)",
                        "Cascade des Pertes PV (STC → AC Net)",
                        "شلال فواقد التحويل الكهروضوئي (STC ← صافي AC)",
                    )
                )
                st.caption(
                    bi(
                        lg,
                        "Exact reconciliation of thermal effect, Saharan dust soiling, inverter/wiring & clipping/fault losses.",
                        "Réconciliation exacte de l'effet thermique, de l'encrassement sable/poussière, de l'onduleur et des défauts.",
                        "مطابقة دقيقة للأثر الحراري، تراكم الغبار الصحراوي، كفاءة العاكس والأسلاك وفواقد الإشباع والأعطال.",
                    )
                )
                wf_df = compute_pv_loss_waterfall(ctx.df)
                st.plotly_chart(chart_pv_waterfall(wf_df), width="stretch")

        with col_sc:
            with st.container(border=True):
                render_section_header(
                    bi(
                        lg,
                        "Irradiance vs. AC Power Curve & Thermal Envelope",
                        "Courbe Irradiance POA vs Puissance AC",
                        "منحنى الإشعاع مقابل القدرة المتناوبة والغلاف الحراري",
                    )
                )
                st.caption(
                    bi(
                        lg,
                        "Colored by PV cell temperature (°C); coral diamonds mark SolarGuard-detected underperformance.",
                        "Coloré par température cellule (°C) ; les losanges corail indiquent les sous-performances détectées.",
                        "ملون حسب درجة حرارة الخلية (°C)؛ تشير المعينات الحمراء إلى نقاط الانخفاض المكتشفة آلياً.",
                    )
                )
                st.plotly_chart(chart_irradiance_power_curve(annotated_df), width="stretch")
    else:
        st.info(
            bi(
                lg,
                "ℹ️ Active dataset is Load-Only (0 kWp installed solar PV). Load & Power-Factor anomalies are monitored below. "
                "Open **ML Forecast & ESS Sim** in the sidebar to size a new Solar PV + Battery system for this facility.",
                "ℹ️ Ce jeu de données contient uniquement la consommation (0 kWc PV installé). Les anomalies de charge sont analysées ci-dessous. "
                "Ouvrez **Prévision IA & Sim BESS** pour dimensionner un système PV + Batterie.",
                "ℹ️ البيانات الحالية تقتصر على الاستهلاك الكهربائي فقط (0 kWp طاقة شمسية مركبة). تُعرض شذوذات الحمل أدناه، "
                "ويمكنك فتح قسم **التنبؤ الذكي ومحاكاة البطاريات** لتحجيم نظام شمسي وبطاريات جديد للمنشأة.",
            )
        )

    with st.container(border=True):
        render_section_header(
            bi(
                lg,
                "SolarGuard Anomaly Timeline & Root-Cause Incident Log",
                "Chronologie des Anomalies & Journal d'Incidents",
                "المخطط الزمني للشذوذات وسجل تشخيص الأسباب الجذرية للحوادث",
            )
        )
        st.plotly_chart(chart_anomaly_timeline(annotated_df), width="stretch")

        if not incidents_df.empty:
            disp = incidents_df.copy()
            disp["Start"] = pd.to_datetime(disp["Start"]).dt.strftime("%Y-%m-%d %H:%M")
            disp["End"] = pd.to_datetime(disp["End"]).dt.strftime("%Y-%m-%d %H:%M")
            disp = disp.rename(columns={"Est. Cost Impact": f"Est. Cost ({sym})"})
            st.dataframe(disp, width="stretch", hide_index=True)
        else:
            st.success(
                bi(
                    lg,
                    "All solar strings, inverters, and load circuits are operating within healthy physical bounds.",
                    "Toutes les chaînes PV, onduleurs et départs électriques fonctionnent dans les limites nominales.",
                    "جميع السلاسل الشمسية والعواكس ودوائر الأحمال تعمل ضمن الحدود الفيزيائية السليمة.",
                )
            )
