"""Core energy engineering analytics: IEC 61724 PV metrics, load diagnostics, FFT, and sizing."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.fft import rfft, rfftfreq

from solarguard.config import GRID_CO2_KG_PER_KWH, TariffScheme
from solarguard.data_generator import dispatch_microgrid_arrays

TOU_ORDER = [
    "Off-Peak (23h-06h)",
    "Shoulder (06h-17h, 21h-23h)",
    "Evening Peak (17h-21h)",
]


def hourly_tou_rates(timestamps: pd.Series, tariff: TariffScheme) -> np.ndarray:
    """Return hourly import tariff rate array based on Algerian/C&I Time-of-Use bands."""
    h = timestamps.dt.hour.to_numpy()
    return np.where(
        (h >= 17) & (h < 21),
        tariff.peak_rate,
        np.where((h >= 23) | (h < 6), tariff.off_peak_rate, tariff.shoulder_rate),
    )


def tou_band_labels(timestamps: pd.Series) -> np.ndarray:
    """Classify each hour into Off-Peak, Shoulder, or Evening Peak tariff periods."""
    h = timestamps.dt.hour.to_numpy()
    return np.where(
        (h >= 17) & (h < 21),
        "Evening Peak (17h-21h)",
        np.where((h >= 23) | (h < 6), "Off-Peak (23h-06h)", "Shoulder (06h-17h, 21h-23h)"),
    )


def compute_monthly_billing_table(df: pd.DataFrame, tariff: TariffScheme) -> pd.DataFrame:
    """Compute monthly electricity bills With vs Without SolarGuard PV+ESS (exact monthly peak billing)."""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "month",
                "load_kwh",
                "pv_kwh",
                "grid_import_kwh",
                "grid_export_kwh",
                "peak_load_kw",
                "net_peak_kw",
                "baseline_bill",
                "solarguard_bill",
                "net_savings",
            ]
        )

    work = df.copy()
    work["rate"] = hourly_tou_rates(work["timestamp"], tariff)
    work["base_energy_cost"] = work["load_kw"] * work["rate"]
    work["actual_import_cost"] = work["grid_import_kw"] * work["rate"]
    work["export_credit"] = work["grid_export_kw"] * tariff.export_feed_in

    monthly = (
        work.set_index("timestamp")
        .resample("ME")
        .agg(
            hours_present=("load_kw", "count"),
            load_kwh=("load_kw", "sum"),
            pv_kwh=("pv_ac_kw", "sum"),
            grid_import_kwh=("grid_import_kw", "sum"),
            grid_export_kwh=("grid_export_kw", "sum"),
            peak_load_kw=("load_kw", "max"),
            net_peak_kw=("grid_import_kw", "max"),
            base_energy_cost=("base_energy_cost", "sum"),
            actual_import_cost=("actual_import_cost", "sum"),
            export_credit=("export_credit", "sum"),
        )
        .reset_index()
    )
    # Filter empty resampled months (if dataset has multi-month gaps)
    monthly = monthly.loc[monthly["hours_present"] > 0].reset_index(drop=True)

    full_month_hours = monthly["timestamp"].dt.days_in_month * 24.0
    proration = (monthly["hours_present"] / full_month_hours).clip(lower=0.05, upper=1.0)

    monthly["month"] = monthly["timestamp"].dt.strftime("%Y-%m")
    monthly["baseline_bill"] = (
        monthly["base_energy_cost"] + monthly["peak_load_kw"] * tariff.demand_charge_per_kw_month * proration
    )
    monthly["solarguard_bill"] = (
        monthly["actual_import_cost"]
        + monthly["net_peak_kw"] * tariff.demand_charge_per_kw_month * proration
        - monthly["export_credit"]
    )
    monthly["net_savings"] = monthly["baseline_bill"] - monthly["solarguard_bill"]
    return monthly


def compute_executive_kpis(
    df: pd.DataFrame,
    pv_capacity_kwp: float,
    battery_capacity_kwh: float,
    tariff: TariffScheme,
) -> dict[str, Any]:
    """Compute comprehensive IEC 61724 PV, electrical demand, carbon, and reconciled tariff KPIs."""
    n_hours = max(len(df), 1)
    scale_annual = 8760.0 / n_hours

    total_pv_kwh = float(df["pv_ac_kw"].sum())
    total_load_kwh = float(df["load_kw"].sum())
    grid_import_kwh = float(df["grid_import_kw"].sum())
    grid_export_kwh = float(df["grid_export_kw"].sum())
    direct_pv_kwh = float(df["direct_pv_kw"].sum())
    batt_to_load_kwh = float(df["battery_to_load_kw"].sum())
    pv_to_batt_kwh = float(df["pv_to_battery_kw"].sum())

    self_sufficiency_pct = (
        100.0 * max(0.0, total_load_kwh - grid_import_kwh) / total_load_kwh if total_load_kwh > 0 else 0.0
    )
    self_consumption_pct = (
        100.0 * min(total_pv_kwh, direct_pv_kwh + pv_to_batt_kwh) / total_pv_kwh if total_pv_kwh > 0 else 0.0
    )

    poa_kwh_m2 = float(df["irradiance_wm2"].sum()) / 1000.0
    has_pv = pv_capacity_kwp > 0 and total_pv_kwh > 0
    eff_kwp = max(float(pv_capacity_kwp), 0.001)
    specific_yield = total_pv_kwh / eff_kwp if has_pv else 0.0
    annualized_specific_yield = specific_yield * scale_annual

    if has_pv and poa_kwh_m2 > 0.5:
        performance_ratio_pct = float(np.clip(100.0 * specific_yield / poa_kwh_m2, 0.0, 100.0))
    else:
        performance_ratio_pct = 0.0

    capacity_factor_pct = 100.0 * total_pv_kwh / (eff_kwp * n_hours) if has_pv else 0.0

    peak_load_kw = float(df["load_kw"].max()) if len(df) else 0.0
    avg_load_kw = float(df["load_kw"].mean()) if len(df) else 0.0
    baseload_p10_kw = float(df["load_kw"].quantile(0.10)) if len(df) else 0.0
    load_factor_pct = 100.0 * avg_load_kw / peak_load_kw if peak_load_kw > 0 else 0.0
    avg_pf = float(df["power_factor"].mean()) if "power_factor" in df.columns else 0.90
    peak_apparent_kva = peak_load_kw / max(avg_pf, 0.5)
    net_grid_peak_kw = float(df["grid_import_kw"].max()) if len(df) else 0.0

    # Exact monthly-reconciled billing & savings
    monthly_bills = compute_monthly_billing_table(df, tariff)
    baseline_bill = float(monthly_bills["baseline_bill"].sum())
    actual_net_bill = float(monthly_bills["solarguard_bill"].sum())
    export_revenue = (
        float(monthly_bills["export_credit"].sum()) if "export_credit" in monthly_bills.columns else 0.0
    )
    net_savings = baseline_bill - actual_net_bill
    savings_pct = 100.0 * net_savings / baseline_bill if baseline_bill > 0 else 0.0

    # Carbon avoidance
    clean_displaced_kwh = direct_pv_kwh + batt_to_load_kwh + grid_export_kwh
    co2_avoided_tons = (clean_displaced_kwh * GRID_CO2_KG_PER_KWH) / 1000.0
    equiv_trees = co2_avoided_tons * 45.5

    # Compact sparklines for all 6 KPI cards
    avg_rate = 0.5 * (tariff.shoulder_rate + tariff.peak_rate)
    daily = (
        df.set_index("timestamp")
        .resample("1D")
        .agg(
            pv_kwh=("pv_ac_kw", "sum"),
            load_kwh=("load_kw", "sum"),
            imp_kwh=("grid_import_kw", "sum"),
            exp_kwh=("grid_export_kw", "sum"),
            poa=("irradiance_wm2", lambda s: s.sum() / 1000.0),
        )
    )
    spark_df = daily.iloc[:: max(len(daily) // 36, 1)] if len(daily) > 45 else daily

    spark_autarky = (
        100.0
        * (spark_df["load_kwh"] - spark_df["imp_kwh"]).clip(lower=0.0)
        / spark_df["load_kwh"].replace(0, np.nan)
    ).fillna(0.0)
    spark_pr = (
        (100.0 * (spark_df["pv_kwh"] / eff_kwp) / spark_df["poa"].replace(0, np.nan)).clip(0.0, 100.0).fillna(0.0)
        if has_pv
        else pd.Series(0.0, index=spark_df.index)
    )
    spark_displaced = (spark_df["load_kwh"] - spark_df["imp_kwh"]).clip(lower=0.0) + spark_df["exp_kwh"]
    spark_sav = (spark_df["load_kwh"] - spark_df["imp_kwh"]) * avg_rate + spark_df[
        "exp_kwh"
    ] * tariff.export_feed_in
    spark_co2 = (spark_displaced * GRID_CO2_KG_PER_KWH) / 1000.0

    return {
        "hours": n_hours,
        "pv_capacity_kwp": pv_capacity_kwp,
        "battery_capacity_kwh": battery_capacity_kwh,
        "total_pv_kwh": total_pv_kwh,
        "total_load_kwh": total_load_kwh,
        "grid_import_kwh": grid_import_kwh,
        "grid_export_kwh": grid_export_kwh,
        "direct_pv_kwh": direct_pv_kwh,
        "batt_to_load_kwh": batt_to_load_kwh,
        "pv_to_batt_kwh": pv_to_batt_kwh,
        "self_sufficiency_pct": self_sufficiency_pct,
        "self_consumption_pct": self_consumption_pct,
        "poa_kwh_m2": poa_kwh_m2,
        "specific_yield_kwh_kwp": specific_yield,
        "annualized_specific_yield": annualized_specific_yield,
        "performance_ratio_pct": performance_ratio_pct,
        "capacity_factor_pct": capacity_factor_pct,
        "peak_load_kw": peak_load_kw,
        "net_grid_peak_kw": net_grid_peak_kw,
        "peak_shaving_kw": max(0.0, peak_load_kw - net_grid_peak_kw),
        "avg_load_kw": avg_load_kw,
        "baseload_p10_kw": baseload_p10_kw,
        "load_factor_pct": load_factor_pct,
        "avg_power_factor": avg_pf,
        "peak_apparent_kva": peak_apparent_kva,
        "avg_cell_temp_day_c": float(df.loc[df["irradiance_wm2"] > 100, "cell_temp_c"].mean())
        if (df["irradiance_wm2"] > 100).any()
        else float(df["cell_temp_c"].mean()),
        "avg_soiling_pct": float(df["soiling_loss_pct"].mean()),
        "baseline_bill": baseline_bill,
        "actual_net_bill": actual_net_bill,
        "export_revenue": export_revenue,
        "net_savings": net_savings,
        "savings_pct": savings_pct,
        "co2_avoided_tons": co2_avoided_tons,
        "equiv_trees": equiv_trees,
        "spark_pv": spark_df["pv_kwh"].round(1).tolist(),
        "spark_load": spark_df["load_kwh"].round(1).tolist(),
        "spark_autarky": spark_autarky.round(1).tolist(),
        "spark_pr": spark_pr.round(1).tolist(),
        "spark_savings": spark_sav.round(1).tolist(),
        "spark_co2": spark_co2.round(3).tolist(),
    }


def compute_pv_loss_waterfall(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize exact signed PV conversion & loss stages in kWh and % of STC theoretical."""
    stc_kwh = float(df["pv_stc_kw"].sum())
    net_ac_kwh = float(df["pv_ac_kw"].sum())
    if stc_kwh <= 0.0:
        return pd.DataFrame(
            [
                ("Theoretical STC Yield", 0.0, 0.0, "absolute"),
                ("Thermal Effect", 0.0, 0.0, "relative"),
                ("Dust & Soiling Loss", 0.0, 0.0, "relative"),
                ("Wiring & Inverter Loss", 0.0, 0.0, "relative"),
                ("Clipping & Fault Loss", 0.0, 0.0, "relative"),
                ("Net AC Energy Delivered", 0.0, 0.0, "total"),
            ],
            columns=["stage", "kwh", "share_pct", "measure"],
        )

    temp_delta = -float(df["loss_temp_kw"].sum())  # negative = heat loss, positive = cold gain
    soil_delta = -float(df["loss_soiling_kw"].sum())
    sys_delta = -float(df["loss_system_kw"].sum())
    clip_fault_delta = net_ac_kwh - (stc_kwh + temp_delta + soil_delta + sys_delta)

    rows = [
        ("Theoretical STC Yield", stc_kwh, 100.0, "absolute"),
        ("Thermal Effect", temp_delta, 100.0 * temp_delta / stc_kwh, "relative"),
        ("Dust & Soiling Loss", soil_delta, 100.0 * soil_delta / stc_kwh, "relative"),
        ("Wiring & Inverter Loss", sys_delta, 100.0 * sys_delta / stc_kwh, "relative"),
        ("Clipping & Fault Loss", clip_fault_delta, 100.0 * clip_fault_delta / stc_kwh, "relative"),
        ("Net AC Energy Delivered", net_ac_kwh, 100.0 * net_ac_kwh / stc_kwh, "total"),
    ]
    return pd.DataFrame(rows, columns=["stage", "kwh", "share_pct", "measure"])


def compute_load_diagnostics(df: pd.DataFrame) -> dict[str, Any]:
    """Compute Load Duration Curve, ordered ToU breakdown, 24x12 heatmap, diurnal bands, and FFT."""
    sorted_load = np.sort(df["load_kw"].to_numpy())[::-1]
    sorted_net_grid = np.sort(df["grid_import_kw"].to_numpy())[::-1]
    pct_exceeded = np.linspace(0.0, 100.0, len(sorted_load))
    step = max(len(sorted_load) // 450, 1)
    ldc_df = pd.DataFrame(
        {
            "pct_hours": pct_exceeded[::step],
            "facility_load_kw": sorted_load[::step],
            "net_grid_import_kw": sorted_net_grid[::step],
        }
    )

    bands = pd.Categorical(tou_band_labels(df["timestamp"]), categories=TOU_ORDER, ordered=True)
    tou_df = (
        df.assign(tou_band=bands)
        .groupby("tou_band", observed=False, as_index=False)
        .agg(
            hours=("load_kw", "count"),
            load_kwh=("load_kw", "sum"),
            pv_kwh=("pv_ac_kw", "sum"),
            grid_import_kwh=("grid_import_kw", "sum"),
            battery_discharge_kwh=("battery_to_load_kw", "sum"),
        )
        .sort_values("tou_band")
        .reset_index(drop=True)
    )
    tou_df["tou_band"] = tou_df["tou_band"].astype(str)
    tou_df["load_share_pct"] = 100.0 * tou_df["load_kwh"] / max(float(tou_df["load_kwh"].sum()), 1.0)

    hm_work = df.assign(
        hour=df["timestamp"].dt.hour,
        month_num=df["timestamp"].dt.month,
    )
    heatmap_pivot = hm_work.pivot_table(index="month_num", columns="hour", values="load_kw", aggfunc="mean")
    month_names = {
        1: "Jan",
        2: "Feb",
        3: "Mar",
        4: "Apr",
        5: "May",
        6: "Jun",
        7: "Jul",
        8: "Aug",
        9: "Sep",
        10: "Oct",
        11: "Nov",
        12: "Dec",
    }
    heatmap_pivot.index = [month_names.get(int(m), str(m)) for m in heatmap_pivot.index]

    dow = df["timestamp"].dt.day_of_week
    day_type = np.where((dow == 4) | (dow == 5), "Weekend (Fri-Sat)", "Workweek (Sun-Thu)")
    diurnal_df = (
        df.assign(hour=df["timestamp"].dt.hour, day_type=day_type)
        .groupby(["day_type", "hour"], as_index=False)
        .agg(
            mean_load_kw=("load_kw", "mean"),
            p10_load_kw=("load_kw", lambda s: float(np.percentile(s, 10))),
            p90_load_kw=("load_kw", lambda s: float(np.percentile(s, 90))),
            mean_pv_kw=("pv_ac_kw", "mean"),
        )
    )

    sig = df["load_kw"].to_numpy(dtype=np.float64)
    sig_centered = sig - np.mean(sig)
    if len(sig_centered) >= 48 and np.std(sig_centered) > 1e-6:
        yf = np.abs(rfft(sig_centered)) / len(sig_centered)
        xf = rfftfreq(len(sig_centered), d=1.0)
        valid = (xf > 1.0 / 240.0) & (xf <= 0.5)
        periods_hours = 1.0 / xf[valid]
        amps = yf[valid] * 2.0
        fft_df = (
            pd.DataFrame({"period_hours": periods_hours, "amplitude_kw": amps})
            .sort_values("amplitude_kw", ascending=False)
            .head(60)
            .sort_values("period_hours")
        )
    else:
        fft_df = pd.DataFrame({"period_hours": [12.0, 24.0, 168.0], "amplitude_kw": [0.0, 0.0, 0.0]})

    return {
        "ldc_df": ldc_df,
        "tou_df": tou_df,
        "heatmap_pivot": heatmap_pivot,
        "diurnal_df": diurnal_df,
        "fft_df": fft_df,
    }


def recommend_optimal_sizing(df: pd.DataFrame, strategy: str = "balanced") -> dict[str, float]:
    """Compute prescriptive engineering PV + Battery ESS sizing from load & irradiance telemetry."""
    n_hours = max(len(df), 1)
    avg_daily_load_kwh = float(df["load_kw"].sum()) * (24.0 / n_hours)
    peak_load_kw = float(df["load_kw"].max()) if len(df) else 50.0
    avg_daily_psh = max(float(df["irradiance_wm2"].sum()) / 1000.0 * (24.0 / n_hours), 3.8)
    pr_est = 0.82

    h = df["timestamp"].dt.hour
    evening_night_kwh_day = float(df.loc[(h >= 17) | (h < 7), "load_kw"].mean()) * 14.0
    daytime_load_kw_p90 = (
        float(df.loc[(h >= 8) & (h <= 16), "load_kw"].quantile(0.90))
        if ((h >= 8) & (h <= 16)).any()
        else peak_load_kw
    )

    if strategy == "peak_shaving":
        rec_pv = (0.70 * avg_daily_load_kwh) / (avg_daily_psh * pr_est)
        rec_ess_kwh = max(0.55 * evening_night_kwh_day, peak_load_kw * 1.5)
        rec_ess_kw = max(0.55 * peak_load_kw, rec_ess_kwh * 0.5)
    elif strategy == "zero_export":
        rec_pv = daytime_load_kw_p90 * 0.95
        rec_ess_kwh = rec_pv * 1.2
        rec_ess_kw = max(rec_ess_kwh * 0.45, 10.0)
    else:  # balanced high-autarky (~75-82% self-sufficiency)
        rec_pv = (0.95 * avg_daily_load_kwh) / (avg_daily_psh * pr_est)
        rec_ess_kwh = 0.72 * evening_night_kwh_day
        rec_ess_kw = max(rec_ess_kwh * 0.42, 0.45 * peak_load_kw)

    return {
        "pv_kwp": round(max(rec_pv, 5.0), 0),
        "ess_kwh": round(max(rec_ess_kwh, 0.0), 0),
        "ess_kw": round(max(rec_ess_kw, 10.0), 0),
    }


def simulate_custom_sizing(
    df: pd.DataFrame,
    baseline_pv_kwp: float,
    target_pv_kwp: float,
    target_batt_kwh: float,
    target_batt_kw: float,
    roundtrip_eff: float = 0.92,
    min_soc_pct: float = 15.0,
) -> pd.DataFrame:
    """Re-simulate hourly PV + Battery ESS dispatch for an arbitrary proposed system sizing."""
    sim = df.copy()
    if baseline_pv_kwp > 0 and df["pv_ac_kw"].max() > 0:
        scale = target_pv_kwp / baseline_pv_kwp
        new_pv_ac = df["pv_ac_kw"].to_numpy(dtype=np.float64) * scale
    else:
        irr = df["irradiance_wm2"].to_numpy(dtype=np.float64)
        tcell = df["cell_temp_c"].to_numpy(dtype=np.float64)
        temp_f = np.clip(1.0 - 0.0040 * (tcell - 25.0), 0.76, 1.03)
        new_pv_ac = target_pv_kwp * (irr / 1000.0) * temp_f * 0.94 * 0.975

    eff_batt_kw = target_batt_kw if target_batt_kwh > 0 else 0.0
    dispatch = dispatch_microgrid_arrays(
        pv_ac_kw=new_pv_ac,
        load_kw=df["load_kw"].to_numpy(dtype=np.float64),
        battery_capacity_kwh=target_batt_kwh,
        battery_max_kw=eff_batt_kw,
        roundtrip_eff=roundtrip_eff,
        min_soc_pct=min_soc_pct,
    )
    sim["pv_ac_kw"] = np.round(new_pv_ac, 3)
    sim["direct_pv_kw"] = np.round(dispatch["direct_pv_kw"], 3)
    sim["pv_to_battery_kw"] = np.round(dispatch["pv_to_battery_kw"], 3)
    sim["battery_to_load_kw"] = np.round(dispatch["battery_to_load_kw"], 3)
    sim["battery_soc_pct"] = np.round(dispatch["battery_soc_pct"], 2)
    sim["grid_import_kw"] = np.round(dispatch["grid_import_kw"], 3)
    sim["grid_export_kw"] = np.round(dispatch["grid_export_kw"], 3)
    return sim


def resample_energy_frame(df: pd.DataFrame, freq_key: str) -> pd.DataFrame:
    """Aggregate hourly energy frame into Hourly ('1h'), Daily ('1D'), Weekly ('1W'), or Monthly ('ME')."""
    if freq_key == "1h":
        return df.copy()

    indexed = df.set_index("timestamp")
    agg = indexed.resample(freq_key).agg(
        pv_ac_kw=("pv_ac_kw", "sum"),
        load_kw=("load_kw", "sum"),
        grid_import_kw=("grid_import_kw", "sum"),
        grid_export_kw=("grid_export_kw", "sum"),
        direct_pv_kw=("direct_pv_kw", "sum"),
        battery_to_load_kw=("battery_to_load_kw", "sum"),
        battery_soc_pct=("battery_soc_pct", "mean"),
        irradiance_wm2=("irradiance_wm2", "mean"),
        ambient_temp_c=("ambient_temp_c", "mean"),
        cell_temp_c=("cell_temp_c", "mean"),
    )
    # Drop empty gaps if any
    agg = agg.dropna(subset=["load_kw"], how="all")
    return agg.reset_index()


def compute_period_deltas(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    pv_capacity_kwp: float,
    battery_capacity_kwh: float,
    tariff: TariffScheme,
) -> dict[str, float]:
    """Compute % deltas vs. preceding equal-length window (or 2nd-half vs 1st-half when full dataset)."""
    if len(df) < 8:
        return {"pv": 0.0, "load": 0.0, "autarky": 0.0, "pr": 0.0, "savings": 0.0, "co2": 0.0}

    start_ts = df["timestamp"].min()
    prior_pool = full_df.loc[full_df["timestamp"] < start_ts]

    if len(prior_pool) >= max(24, len(df) // 2):
        prev_df = prior_pool.iloc[-len(df) :].reset_index(drop=True)
        curr_df = df
    else:
        mid = len(df) // 2
        prev_df = df.iloc[:mid].reset_index(drop=True)
        curr_df = df.iloc[mid:].reset_index(drop=True)

    c_kpi = compute_executive_kpis(curr_df, pv_capacity_kwp, battery_capacity_kwh, tariff)
    p_kpi = compute_executive_kpis(prev_df, pv_capacity_kwp, battery_capacity_kwh, tariff)

    # Normalize totals to hourly rates in case window lengths differ slightly
    c_hr = max(c_kpi["hours"], 1)
    p_hr = max(p_kpi["hours"], 1)

    def _pct_change(curr_val: float, prev_val: float) -> float:
        if abs(prev_val) < 1e-6:
            return 0.0
        return float(np.clip(100.0 * (curr_val - prev_val) / abs(prev_val), -999.0, 999.0))

    return {
        "pv": round(_pct_change(c_kpi["total_pv_kwh"] / c_hr, p_kpi["total_pv_kwh"] / p_hr), 1),
        "load": round(_pct_change(c_kpi["total_load_kwh"] / c_hr, p_kpi["total_load_kwh"] / p_hr), 1),
        "autarky": round(c_kpi["self_sufficiency_pct"] - p_kpi["self_sufficiency_pct"], 1),
        "pr": round(c_kpi["performance_ratio_pct"] - p_kpi["performance_ratio_pct"], 1),
        "savings": round(_pct_change(c_kpi["net_savings"] / c_hr, p_kpi["net_savings"] / p_hr), 1),
        "co2": round(_pct_change(c_kpi["co2_avoided_tons"] / c_hr, p_kpi["co2_avoided_tons"] / p_hr), 1),
    }


def compute_highlighted_bar_series(
    df: pd.DataFrame,
    metric_col: str = "load_kw",
    freq_key: str = "1D",
    z_threshold: float = 3.0,
) -> dict[str, Any]:
    """Aggregate metric by 1h/1D/1W/ME, locate maximum bar, % changes, and |z-score| > 3 outliers."""
    col = metric_col if metric_col in df.columns else "load_kw"
    agg_df = resample_energy_frame(df, freq_key)
    if agg_df.empty:
        return {
            "bars_df": pd.DataFrame(
                columns=["timestamp", "value", "pct_vs_prev", "pct_vs_mean", "z_score", "is_max", "is_z_anomaly"]
            ),
            "max_val": 0.0,
            "max_ts_label": "-",
            "max_pct_vs_mean": 0.0,
            "max_pct_vs_prev": 0.0,
            "anomaly_count": 0,
            "unit": "kW" if freq_key == "1h" else "kWh",
        }

    # Also detect hourly z > 3 spikes rolled into each bucket so coarse buckets (Weekly/Monthly) retain spike visibility
    raw_vals = df[col].to_numpy(dtype=np.float64)
    raw_std = float(np.std(raw_vals))
    raw_z = (raw_vals - float(np.mean(raw_vals))) / raw_std if raw_std > 1e-6 else np.zeros_like(raw_vals)
    hourly_z_flag = pd.Series(np.abs(raw_z) > z_threshold, index=df["timestamp"])
    bucket_has_hourly_z = (
        hourly_z_flag.resample(freq_key)
        .max()
        .reindex(agg_df.set_index("timestamp").index, fill_value=False)
        .to_numpy()
        if freq_key != "1h"
        else (np.abs(raw_z) > z_threshold)
    )

    vals = agg_df[col].to_numpy(dtype=np.float64)
    mean_val = float(np.mean(vals)) if len(vals) else 0.0
    std_val = float(np.std(vals)) if len(vals) else 0.0
    z_scores = (vals - mean_val) / std_val if std_val > 1e-6 else np.zeros_like(vals)

    prev_vals = np.roll(vals, 1)
    prev_vals[0] = vals[0]
    with np.errstate(divide="ignore", invalid="ignore"):
        pct_vs_prev = np.where(np.abs(prev_vals) > 1e-6, 100.0 * (vals - prev_vals) / np.abs(prev_vals), 0.0)
        pct_vs_prev[0] = 0.0
    pct_vs_mean = 100.0 * (vals - mean_val) / max(abs(mean_val), 1e-6)

    max_pos = int(np.argmax(vals))
    is_max = np.zeros(len(vals), dtype=bool)
    is_max[max_pos] = True
    is_z_anom = (np.abs(z_scores) > z_threshold) | bucket_has_hourly_z

    fmt_map = {"1h": "%Y-%m-%d %H:%M", "1D": "%Y-%m-%d", "1W": "%Y-%m-%d", "ME": "%Y-%m"}
    ts_fmt = fmt_map.get(freq_key, "%Y-%m-%d")

    bars_df = pd.DataFrame(
        {
            "timestamp": agg_df["timestamp"],
            "label": agg_df["timestamp"].dt.strftime(ts_fmt),
            "value": np.round(vals, 2),
            "pct_vs_prev": np.round(pct_vs_prev, 1),
            "pct_vs_mean": np.round(pct_vs_mean, 1),
            "z_score": np.round(z_scores, 2),
            "is_max": is_max,
            "is_z_anomaly": is_z_anom,
        }
    )

    return {
        "bars_df": bars_df,
        "max_idx": max_pos,
        "max_val": float(vals[max_pos]),
        "mean_val": mean_val,
        "max_ts_label": str(bars_df["label"].iloc[max_pos]),
        "max_pct_vs_mean": float(bars_df["pct_vs_mean"].iloc[max_pos]),
        "max_pct_vs_prev": float(bars_df["pct_vs_prev"].iloc[max_pos]),
        "anomaly_count": int(is_z_anom.sum()),
        "hourly_z3_count": int((np.abs(raw_z) > z_threshold).sum()),
        "unit": "kW" if freq_key == "1h" else "kWh",
    }


def compute_weekday_hour_heatmap(
    df: pd.DataFrame,
    metric_col: str = "load_kw",
) -> dict[str, Any]:
    """Compute Weekday (Mon-Sun) x Hour (0-23) intensity matrix, peak hour, and after-18:00 share."""
    col = metric_col if metric_col in df.columns else "load_kw"
    weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    if df.empty:
        empty_piv = pd.DataFrame(0.0, index=weekday_names, columns=list(range(24)))
        return {
            "pivot_df": empty_piv,
            "peak_hour": 12,
            "peak_hour_label": "12:00",
            "peak_weekday": "Mon",
            "peak_kw": 0.0,
            "after_18_share_pct": 0.0,
            "daytime_share_pct": 0.0,
        }

    work = df.assign(
        dow=df["timestamp"].dt.day_of_week,
        hour=df["timestamp"].dt.hour,
    )
    piv = work.pivot_table(index="dow", columns="hour", values=col, aggfunc="mean")
    piv = piv.reindex(index=range(7), columns=range(24), fill_value=0.0).fillna(0.0)
    piv.index = weekday_names

    hourly_means = work.groupby("hour")[col].mean()
    peak_hr = int(hourly_means.idxmax()) if not hourly_means.empty else 12

    flat_idx = int(np.argmax(piv.values))
    pk_r, pk_c = divmod(flat_idx, piv.shape[1])
    peak_weekday = weekday_names[pk_r]
    peak_cell_kw = float(piv.values[pk_r, pk_c])

    total_energy = float(work[col].sum())
    after_18_energy = float(work.loc[work["hour"] >= 18, col].sum())
    daytime_energy = float(work.loc[(work["hour"] >= 8) & (work["hour"] < 18), col].sum())
    after_18_pct = 100.0 * after_18_energy / total_energy if total_energy > 0 else 0.0
    daytime_pct = 100.0 * daytime_energy / total_energy if total_energy > 0 else 0.0

    return {
        "pivot_df": piv,
        "peak_hour": peak_hr,
        "peak_hour_label": f"{peak_hr:02d}:00",
        "peak_cell_hour_label": f"{pk_c:02d}:00",
        "peak_weekday": peak_weekday,
        "peak_kw": round(peak_cell_kw, 1),
        "after_18_share_pct": round(after_18_pct, 1),
        "daytime_share_pct": round(daytime_pct, 1),
    }


def compute_scenario_comparison(
    df: pd.DataFrame,
    pv_capacity_kwp: float,
    battery_capacity_kwh: float,
    battery_max_kw: float,
    tariff: TariffScheme,
) -> pd.DataFrame:
    """Compare Grid-Only vs. Solar PV Only vs. Solar PV + Battery ESS across energy & ROI metrics."""
    from solarguard.economics import compute_lifecycle_economics

    if pv_capacity_kwp > 0:
        eff_pv = float(pv_capacity_kwp)
        eff_ess = float(battery_capacity_kwh) if battery_capacity_kwh > 0 else round(eff_pv * 1.2, 0)
        eff_pcs = float(battery_max_kw) if battery_max_kw > 0 else round(eff_ess * 0.45, 0)
    else:
        rec = recommend_optimal_sizing(df, strategy="balanced")
        eff_pv = rec["pv_kwp"]
        eff_ess = rec["ess_kwh"]
        eff_pcs = rec["ess_kw"]

    scenarios = [
        ("Grid-Only Baseline", 0.0, 0.0, 0.0),
        ("Solar PV Only", eff_pv, 0.0, 0.0),
        ("Solar PV + Battery ESS", eff_pv, eff_ess, eff_pcs),
    ]

    rows = []
    for name, s_pv, s_ess, s_pcs in scenarios:
        sim_df = simulate_custom_sizing(
            df=df,
            baseline_pv_kwp=pv_capacity_kwp,
            target_pv_kwp=s_pv,
            target_batt_kwh=s_ess,
            target_batt_kw=s_pcs,
        )
        kp = compute_executive_kpis(sim_df, s_pv, s_ess, tariff)
        if s_pv > 0 or s_ess > 0:
            ec = compute_lifecycle_economics(
                df=sim_df,
                tariff=tariff,
                pv_capacity_kwp=s_pv,
                battery_capacity_kwh=s_ess,
                pv_capex_per_kwp=tariff.default_pv_capex_per_kwp,
                ess_capex_per_kwh=tariff.default_ess_capex_per_kwh,
            )
            lcoe_val = round(ec["hybrid_lcoe"], 2)
            pb_val = f"{ec['simple_payback_yr']:.1f}" if ec["simple_payback_yr"] is not None else ">25"
        else:
            lcoe_val = 0.0
            pb_val = "-"

        rows.append(
            {
                "Scenario": name,
                "PV (kWp)": round(s_pv, 0),
                "Battery (kWh)": round(s_ess, 0),
                "Self-Sufficiency (%)": round(kp["self_sufficiency_pct"], 1),
                "Grid Import (kWh)": round(kp["grid_import_kwh"], 0),
                "Peak Grid (kW)": round(kp["net_grid_peak_kw"], 1),
                "Period Bill": round(kp["actual_net_bill"], 0),
                "Net Savings": round(kp["net_savings"], 0),
                "Savings (%)": round(kp["savings_pct"], 1),
                "Hybrid LCOE": lcoe_val,
                "Payback (yr)": pb_val,
            }
        )

    return pd.DataFrame(rows)
