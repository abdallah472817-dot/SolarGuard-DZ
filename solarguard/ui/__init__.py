"""Shared Streamlit UI context, caching wrappers, filters, sample-data loader, and exports."""

from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from solarguard.analytics import (
    compute_executive_kpis,
    compute_highlighted_bar_series,
    compute_period_deltas,
    compute_scenario_comparison,
    compute_weekday_hour_heatmap,
)
from solarguard.anomaly import detect_energy_anomalies
from solarguard.config import (
    FACILITY_PRESETS,
    TARIFF_PROFILES,
    WILAYAS_CATALOG,
    TariffScheme,
    bi,
    preset_display_label,
    tariff_display_name,
    tr,
    wilaya_display_name,
)
from solarguard.data_generator import generate_facility_telemetry
from solarguard.data_loader import (
    ValidationResult,
    auto_detect_mapping,
    normalize_custom_dataset,
    read_uploaded_table,
    validate_telemetry_dataframe,
)
from solarguard.economics import compute_lifecycle_economics
from solarguard.exporter import build_pdf_audit_report
from solarguard.forecasting import run_energy_forecast
from solarguard.ui.theme import (
    inject_custom_css,
    inject_rtl_css,
    render_heatmap_stat_pills,
    render_insight_card,
    render_page_banner,
    render_section_header,
    render_sidebar_brand,
    render_signal_ledger,
)

__all__ = [
    "CATEGORY_CHANNEL_LABELS",
    "GRANULARITY_LABELS",
    "AppContext",
    "build_sidebar_and_context",
    "cached_bar_series",
    "cached_detect_anomalies",
    "cached_generate_telemetry",
    "cached_run_forecast",
    "cached_scenario_comparison",
    "cached_weekday_hour_heatmap",
    "inject_custom_css",
    "inject_rtl_css",
    "render_heatmap_stat_pills",
    "render_insight_card",
    "render_page_banner",
    "render_section_header",
    "render_sidebar_brand",
    "render_signal_ledger",
]

WINDOW_PRESET_LABELS = {
    "Full Dataset": ("Full Dataset", "Jeu Complet", "كامل البيانات"),
    "Q1 (Jan–Mar)": ("Q1 (Jan–Mar)", "T1 (Jan–Mar)", "الربع 1 (يناير–مارس)"),
    "Q2 (Apr–Jun)": ("Q2 (Apr–Jun)", "T2 (Avr–Juin)", "الربع 2 (أبريل–يونيو)"),
    "Q3 Peak Summer (Jul–Sep)": (
        "Q3 Peak Summer (Jul–Sep)",
        "T3 Été (Juil–Sep)",
        "الربع 3 ذروة الصيف (يوليو–سبتمبر)",
    ),
    "Q4 (Oct–Dec)": ("Q4 (Oct–Déc)", "T4 (Oct–Déc)", "الربع 4 (أكتوبر–ديسمبر)"),
    "Custom Date Range": ("Custom Date Range", "Plage Personnalisée", "نطاق زمني مخصص"),
}

CATEGORY_CHANNEL_LABELS = {
    "load_kw": ("Facility Demand (Load)", "Demande Site (Charge)", "الحمل الكهربائي للمنشأة"),
    "pv_ac_kw": ("Solar PV Generation", "Production Solaire PV", "إنتاج الطاقة الشمسية"),
    "grid_import_kw": ("Net Grid Import", "Import Réseau Net", "صافي استيراد الشبكة"),
    "battery_to_load_kw": ("Battery ESS Dispatch", "Décharge Batterie BESS", "تفريغ البطاريات"),
}

GRANULARITY_LABELS = {
    "1D": ("Daily", "Journalier", "يومي"),
    "1W": ("Weekly", "Hebdomadaire", "أسبوعي"),
    "ME": ("Monthly", "Mensuel", "شهري"),
    "1h": ("Hourly", "Horaire", "ساعي"),
}

SAMPLE_CSV_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "sample_solarguard_oran_2026.csv"


@dataclass
class AppContext:
    lang: str
    site_label: str
    sector_label: str
    wilaya_key: str
    pv_capacity_kwp: float
    battery_capacity_kwh: float
    battery_max_kw: float
    tariff: TariffScheme
    df: pd.DataFrame
    full_df: pd.DataFrame
    kpis: dict[str, Any]
    is_custom_upload: bool
    period_deltas: dict[str, float] = None  # type: ignore[assignment]
    active_category: str = "load_kw"
    default_granularity: str = "1D"
    validation: ValidationResult | None = None

    def __post_init__(self) -> None:
        if self.period_deltas is None:
            self.period_deltas = {"pv": 0.0, "load": 0.0, "autarky": 0.0, "pr": 0.0, "savings": 0.0, "co2": 0.0}


@st.cache_data(show_spinner=False)
def cached_generate_telemetry(preset_key: str, wilaya_key: str) -> pd.DataFrame:
    return generate_facility_telemetry(preset_key=preset_key, wilaya_override=wilaya_key, year=2026)


@st.cache_data(show_spinner=False)
def cached_detect_anomalies(
    df: pd.DataFrame,
    pv_kwp: float,
    contamination: float,
    avg_rate: float,
) -> dict[str, Any]:
    return detect_energy_anomalies(
        df=df,
        pv_capacity_kwp=pv_kwp,
        contamination=contamination,
        avg_tariff_rate=avg_rate,
    )


@st.cache_data(show_spinner=False)
def cached_run_forecast(
    df: pd.DataFrame,
    target_col: str,
    horizon_hours: int,
) -> dict[str, Any]:
    return run_energy_forecast(df=df, target_col=target_col, horizon_hours=horizon_hours)


@st.cache_data(show_spinner=False)
def cached_bar_series(
    df: pd.DataFrame,
    metric_col: str,
    freq_key: str,
) -> dict[str, Any]:
    return compute_highlighted_bar_series(df=df, metric_col=metric_col, freq_key=freq_key)


@st.cache_data(show_spinner=False)
def cached_weekday_hour_heatmap(
    df: pd.DataFrame,
    metric_col: str = "load_kw",
) -> dict[str, Any]:
    return compute_weekday_hour_heatmap(df=df, metric_col=metric_col)


@st.cache_data(show_spinner=False)
def cached_scenario_comparison(
    df: pd.DataFrame,
    pv_capacity_kwp: float,
    battery_capacity_kwh: float,
    battery_max_kw: float,
    tariff_key: str,
) -> pd.DataFrame:
    t_scheme = TARIFF_PROFILES.get(tariff_key, TARIFF_PROFILES["sonelgaz_mt_tou"])
    return compute_scenario_comparison(
        df=df,
        pv_capacity_kwp=pv_capacity_kwp,
        battery_capacity_kwh=battery_capacity_kwh,
        battery_max_kw=battery_max_kw,
        tariff=t_scheme,
    )


def build_sidebar_and_context() -> AppContext:
    """Render global filters, sample-data loader, validator, and quick CSV/PDF exports."""
    with st.sidebar:
        active_lang_hint = st.session_state.get("sg_lang") or "en"
        render_sidebar_brand(tr(active_lang_hint, "app_subtitle"), lang=active_lang_hint)

        lang = st.radio(
            "Language / Langue / اللغة",
            options=["en", "fr", "ar"],
            format_func=lambda k: {"en": "English", "fr": "Français", "ar": "العربية"}.get(k, k),
            horizontal=True,
            key="sg_lang",
            label_visibility="collapsed",
        )
        if lang == "ar":
            inject_rtl_css()

        st.divider()

        st.markdown(
            f'<div class="sg-sb-section">{html.escape(tr(lang, "sidebar_data_source"))}</div>',
            unsafe_allow_html=True,
        )
        source_mode = st.radio(
            "Source Mode",
            options=["preset", "upload"],
            format_func=lambda m: tr(lang, "mode_preset") if m == "preset" else tr(lang, "mode_upload"),
            key="sg_source_mode",
            label_visibility="collapsed",
        )

        is_custom = False
        validation_res: ValidationResult | None = None

        if source_mode == "preset":
            preset_keys = list(FACILITY_PRESETS.keys())
            sel_preset_key = st.selectbox(
                bi(lang, "Site / Meter Profile", "Site / Compteur", "الموقع / العداد"),
                options=preset_keys,
                format_func=lambda k: preset_display_label(FACILITY_PRESETS[k], lang),
                key="sg_preset_key",
            )
            preset = FACILITY_PRESETS[sel_preset_key]

            wilaya_keys = list(WILAYAS_CATALOG.keys())
            default_w_idx = wilaya_keys.index(preset.wilaya) if preset.wilaya in wilaya_keys else 0
            sel_wilaya = st.selectbox(
                bi(
                    lang,
                    "Climatic Wilaya (Solar Atlas)",
                    "Wilaya Climatique (Atlas Solaire)",
                    "الولاية المناخية (الأطلس الشمسي)",
                ),
                options=wilaya_keys,
                index=default_w_idx,
                format_func=lambda k: (
                    f"{WILAYAS_CATALOG[k].code} - {wilaya_display_name(WILAYAS_CATALOG[k], lang)}"
                ),
                key=f"sg_wilaya_{sel_preset_key}",
            )

            full_df = cached_generate_telemetry(sel_preset_key, sel_wilaya)
            site_label = preset_display_label(preset, lang).split("(")[0].strip()
            sector_label = preset.sector
            pv_kwp = preset.pv_capacity_kwp
            batt_kwh = preset.battery_capacity_kwh
            batt_kw = preset.battery_max_kw
        else:
            uploaded = st.file_uploader(
                bi(lang, "CSV / Excel (.xlsx)", "CSV / Excel (.xlsx)", "ملف CSV / Excel (.xlsx)"),
                type=["csv", "xlsx", "xls"],
                key="sg_uploader",
            )
            if st.button(
                bi(lang, "⚡ Load Bundled Sample CSV", "⚡ Charger l'Exemple CSV", "⚡ تحميل البيانات النموذجية"),
                key="sg_load_sample_btn",
                width="stretch",
            ):
                st.session_state["_sg_use_bundled_sample"] = True

            sel_wilaya = st.selectbox(
                bi(lang, "Reference Wilaya Climate", "Wilaya de Référence", "الولاية المرجعية للمناخ"),
                options=list(WILAYAS_CATALOG.keys()),
                format_func=lambda k: (
                    f"{WILAYAS_CATALOG[k].code} - {wilaya_display_name(WILAYAS_CATALOG[k], lang)}"
                ),
                key="sg_upload_wilaya",
            )

            if uploaded is not None:
                st.session_state["_sg_use_bundled_sample"] = False
                try:
                    raw_df = read_uploaded_table(uploaded.getvalue(), uploaded.name)
                    auto_map = auto_detect_mapping(list(raw_df.columns))
                    cols_with_none = [None, *list(raw_df.columns)]

                    with st.expander(
                        bi(lang, "Column Mapping & Units", "Correspondance des Colonnes", "ربط الأعمدة والوحدات"),
                        expanded=False,
                    ):
                        ts_col = st.selectbox(
                            bi(lang, "Timestamp Column", "Colonne Horodatage", "عمود التاريخ والوقت"),
                            options=list(raw_df.columns),
                            index=list(raw_df.columns).index(auto_map["timestamp"])
                            if auto_map["timestamp"] in raw_df.columns
                            else 0,
                        )
                        ld_col = st.selectbox(
                            bi(
                                lang,
                                "Load / Consumption Column",
                                "Colonne Consommation",
                                "عمود الاستهلاك الكهربائي",
                            ),
                            options=cols_with_none,
                            index=cols_with_none.index(auto_map["load_kw"])
                            if auto_map["load_kw"] in cols_with_none
                            else 0,
                        )
                        pv_col = st.selectbox(
                            bi(
                                lang, "Solar PV Power Column", "Colonne Production PV", "عمود إنتاج الطاقة الشمسية"
                            ),
                            options=cols_with_none,
                            index=cols_with_none.index(auto_map["pv_ac_kw"])
                            if auto_map["pv_ac_kw"] in cols_with_none
                            else 0,
                        )
                        irr_col = st.selectbox(
                            bi(
                                lang,
                                "Irradiance (W/m²) Column",
                                "Colonne Irradiance (W/m²)",
                                "عمود الإشعاع الشمسي (W/m²)",
                            ),
                            options=cols_with_none,
                            index=cols_with_none.index(auto_map["irradiance_wm2"])
                            if auto_map["irradiance_wm2"] in cols_with_none
                            else 0,
                        )
                        unit_label = st.selectbox(
                            bi(lang, "Power Unit", "Unité de Puissance", "وحدة القدرة"),
                            ["kW / kWh", "W / Wh (÷1000)", "MW / MWh (×1000)"],
                        )
                        unit_mult = 0.001 if "W /" in unit_label else (1000.0 if "MW" in unit_label else 1.0)
                        user_kwp = st.number_input(
                            bi(
                                lang,
                                "Installed PV (kWp, 0 = auto)",
                                "PV Installé (kWc, 0 = auto)",
                                "قدرة الألواح (kWp، 0 = تلقائي)",
                            ),
                            min_value=0.0,
                            value=0.0,
                            step=10.0,
                        )
                        user_ess = st.number_input(
                            bi(lang, "Battery ESS (kWh)", "Batterie BESS (kWh)", "سعة البطارية (kWh)"),
                            min_value=0.0,
                            value=0.0,
                            step=25.0,
                        )

                    user_map = {
                        "timestamp": ts_col,
                        "load_kw": ld_col,
                        "pv_ac_kw": pv_col,
                        "irradiance_wm2": irr_col,
                        "ambient_temp_c": auto_map.get("ambient_temp_c"),
                        "cell_temp_c": auto_map.get("cell_temp_c"),
                        "battery_soc_pct": auto_map.get("battery_soc_pct"),
                    }
                    validation_res = validate_telemetry_dataframe(raw_df, user_map)
                    if not validation_res.is_valid:
                        raise ValueError(" ".join(validation_res.errors))

                    for w_msg in validation_res.warnings[:2]:
                        st.caption(f"⚠️ {w_msg}")

                    full_df, meta = normalize_custom_dataset(
                        raw_df=raw_df,
                        mapping=user_map,
                        unit_multiplier=unit_mult,
                        assumed_pv_kwp=user_kwp if user_kwp > 0 else None,
                        assumed_battery_kwh=user_ess,
                        assumed_battery_kw=user_ess * 0.5,
                    )
                    site_label = uploaded.name
                    sector_label = "Custom Uploaded Telemetry"
                    pv_kwp = user_kwp if user_kwp > 0 else meta["inferred_pv_kwp"]
                    batt_kwh = user_ess
                    batt_kw = user_ess * 0.5
                    is_custom = True
                    st.success(
                        bi(
                            lang,
                            f"Validated {meta['hourly_rows']:,} hourly rows ({meta['completeness_pct']}% complete).",
                            f"{meta['hourly_rows']:,} lignes horaires validées ({meta['completeness_pct']}% valides).",
                            f"تم التحقق من {meta['hourly_rows']:,} سجل ساعي ({meta['completeness_pct']}% مكتمل).",
                        )
                    )
                except (ValueError, KeyError, TypeError, pd.errors.ParserError, OSError) as exc:
                    st.error(
                        bi(
                            lang,
                            f"Validation error: {exc} Reverting to Oran sample telemetry.",
                            f"Erreur de validation : {exc} Chargement du site d'Oran.",
                            f"خطأ في التحقق من البيانات: {exc} يتم عرض بيانات وهران المرجعية.",
                        )
                    )
                    full_df = cached_generate_telemetry("oran_industrial", sel_wilaya)
                    site_label = bi(
                        lang, "Oran Industrial Plant", "Usine Industrielle d'Oran", "المصنع الصناعي بوهران"
                    )
                    sector_label = "Industrial Manufacturing"
                    pv_kwp = 250.0
                    batt_kwh = 300.0
                    batt_kw = 120.0
            elif st.session_state.get("_sg_use_bundled_sample") and SAMPLE_CSV_PATH.exists():
                raw_sample = read_uploaded_table(SAMPLE_CSV_PATH.read_bytes(), SAMPLE_CSV_PATH.name)
                s_map = auto_detect_mapping(list(raw_sample.columns))
                validation_res = validate_telemetry_dataframe(raw_sample, s_map)
                full_df, meta = normalize_custom_dataset(
                    raw_df=raw_sample,
                    mapping=s_map,
                    assumed_pv_kwp=250.0,
                    assumed_battery_kwh=300.0,
                    assumed_battery_kw=120.0,
                )
                site_label = "sample_solarguard_oran_2026.csv"
                sector_label = "Bundled Sample CSV"
                pv_kwp = 250.0
                batt_kwh = 300.0
                batt_kw = 120.0
                is_custom = True
                st.success(
                    bi(
                        lang,
                        f"Sample CSV loaded ({meta['hourly_rows']:,}h).",
                        f"Exemple CSV chargé ({meta['hourly_rows']:,}h).",
                        f"تم تحميل ملف العينة ({meta['hourly_rows']:,} ساعة).",
                    )
                )
            else:
                st.info(
                    bi(
                        lang,
                        "Upload a CSV/XLSX file or click 'Load Bundled Sample CSV' above.",
                        "Importez un fichier CSV/XLSX ou cliquez sur « Charger l'Exemple CSV ».",
                        "ارفع ملف CSV/XLSX أو اضغط على زر تحميل البيانات النموذجية أعلاه.",
                    )
                )
                full_df = cached_generate_telemetry("oran_industrial", sel_wilaya)
                site_label = bi(
                    lang, "Oran Industrial Plant", "Usine Industrielle d'Oran", "المصنع الصناعي بوهران"
                )
                sector_label = "Industrial Manufacturing"
                pv_kwp = 250.0
                batt_kwh = 300.0
                batt_kw = 120.0

        st.divider()
        st.markdown(
            f'<div class="sg-sb-section">{html.escape(tr(lang, "date_window"))}</div>',
            unsafe_allow_html=True,
        )
        min_date = full_df["timestamp"].min().date()
        max_date = full_df["timestamp"].max().date()

        window_preset = st.selectbox(
            "Period Preset",
            options=list(WINDOW_PRESET_LABELS.keys()),
            format_func=lambda opt: bi(lang, *WINDOW_PRESET_LABELS[opt]),
            key="sg_window_preset",
            label_visibility="collapsed",
        )

        if window_preset == "Custom Date Range":
            date_sel = st.date_input(
                bi(lang, "Select Range", "Sélectionner la Période", "اختر النطاق الزمني"),
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="sg_custom_dates",
            )
            if isinstance(date_sel, (tuple, list)) and len(date_sel) == 2:
                d_start, d_end = date_sel[0], date_sel[1]
            else:
                d_start, d_end = min_date, max_date
            filtered_df = full_df.loc[
                (full_df["timestamp"].dt.date >= d_start) & (full_df["timestamp"].dt.date <= d_end)
            ].reset_index(drop=True)
        elif window_preset.startswith("Q1"):
            filtered_df = full_df.loc[full_df["timestamp"].dt.month.isin([1, 2, 3])].reset_index(drop=True)
        elif window_preset.startswith("Q2"):
            filtered_df = full_df.loc[full_df["timestamp"].dt.month.isin([4, 5, 6])].reset_index(drop=True)
        elif window_preset.startswith("Q3"):
            filtered_df = full_df.loc[full_df["timestamp"].dt.month.isin([7, 8, 9])].reset_index(drop=True)
        elif window_preset.startswith("Q4"):
            filtered_df = full_df.loc[full_df["timestamp"].dt.month.isin([10, 11, 12])].reset_index(drop=True)
        else:
            filtered_df = full_df

        if len(filtered_df) < 24:
            if window_preset != "Full Dataset":
                st.caption(
                    bi(
                        lang,
                        "⚠️ Selected window has <24h in dataset; showing full dataset.",
                        "⚠️ La période choisie contient <24h ; affichage complet.",
                        "⚠️ الفترة المختارة أقل من 24 ساعة؛ يتم عرض كامل البيانات.",
                    )
                )
            filtered_df = full_df

        # Category & Granularity Filters
        f_col1, f_col2 = st.columns(2)
        with f_col1:
            active_cat = st.selectbox(
                bi(lang, "Category / Meter", "Catégorie", "القناة / الفئة"),
                options=list(CATEGORY_CHANNEL_LABELS.keys()),
                format_func=lambda k: bi(lang, *CATEGORY_CHANNEL_LABELS[k]),
                key="sg_category_filter",
            )
        with f_col2:
            def_gran = st.selectbox(
                bi(lang, "Granularity", "Granularité", "الدقة الزمنية"),
                options=list(GRANULARITY_LABELS.keys()),
                index=0,
                format_func=lambda k: bi(lang, *GRANULARITY_LABELS[k]),
                key="sg_granularity_filter",
            )

        st.markdown(
            f'<div class="sg-sb-section" style="margin-top:0.35rem;">{html.escape(tr(lang, "tariff_profile"))}</div>',
            unsafe_allow_html=True,
        )
        tariff_keys = list(TARIFF_PROFILES.keys())
        sel_tariff_key = st.selectbox(
            "Tariff",
            options=tariff_keys,
            format_func=lambda k: tariff_display_name(TARIFF_PROFILES[k], lang),
            key="sg_tariff_key",
            label_visibility="collapsed",
        )
        tariff = TARIFF_PROFILES[sel_tariff_key]

    kpis = compute_executive_kpis(
        df=filtered_df,
        pv_capacity_kwp=pv_kwp,
        battery_capacity_kwh=batt_kwh,
        tariff=tariff,
    )
    p_deltas = compute_period_deltas(
        df=filtered_df,
        full_df=full_df,
        pv_capacity_kwp=pv_kwp,
        battery_capacity_kwh=batt_kwh,
        tariff=tariff,
    )

    with st.sidebar:
        # Quick 1-click CSV & PDF Export bar
        ex_c1, ex_c2 = st.columns(2)
        with ex_c1:
            st.download_button(
                label="⬇ CSV",
                data=filtered_df.to_csv(index=False).encode("utf-8"),
                file_name="SolarGuard_Active_Telemetry.csv",
                mime="text/csv",
                key="sb_dl_csv",
                width="stretch",
            )
        with ex_c2:
            econ_quick = compute_lifecycle_economics(
                df=filtered_df,
                tariff=tariff,
                pv_capacity_kwp=pv_kwp,
                battery_capacity_kwh=batt_kwh,
                pv_capex_per_kwp=tariff.default_pv_capex_per_kwp,
                ess_capex_per_kwh=tariff.default_ess_capex_per_kwh,
            )
            anom_quick = cached_detect_anomalies(
                filtered_df, pv_kwp, 0.025, 0.5 * (tariff.shoulder_rate + tariff.peak_rate)
            )
            pdf_bytes = build_pdf_audit_report(
                site_label=site_label,
                wilaya_name=WILAYAS_CATALOG.get(sel_wilaya, WILAYAS_CATALOG["Oran"]).name,
                kpis=kpis,
                econ=econ_quick,
                anom_summary=anom_quick["summary"],
                incidents_df=anom_quick["incidents_df"],
                currency_symbol=tariff.symbol,
            )
            st.download_button(
                label="⬇ PDF",
                data=pdf_bytes,
                file_name="SolarGuard_Audit_Report.pdf",
                mime="application/pdf",
                key="sb_dl_pdf",
                width="stretch",
            )

        t_start = filtered_df["timestamp"].min().strftime("%Y-%m-%d")
        t_end = filtered_df["timestamp"].max().strftime("%Y-%m-%d")
        active_lbl = bi(lang, "telemetry active", "mesures actives", "ساعة قياس نشطة")
        st.markdown(
            f"""
            <div class="sg-sb-status">
                <strong style="color:#F2F4EE;"><span class="sg-ltr">{len(filtered_df):,} h</span></strong> {active_lbl}<br/>
                <span style="color:#8A9080;" class="sg-ltr">{t_start} → {t_end}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return AppContext(
        lang=lang,
        site_label=site_label,
        sector_label=sector_label,
        wilaya_key=sel_wilaya,
        pv_capacity_kwp=pv_kwp,
        battery_capacity_kwh=batt_kwh,
        battery_max_kw=batt_kw,
        tariff=tariff,
        df=filtered_df,
        full_df=full_df,
        kpis=kpis,
        is_custom_upload=is_custom,
        period_deltas=p_deltas,
        active_category=active_cat,
        default_granularity=def_gran,
        validation=validation_res,
    )
