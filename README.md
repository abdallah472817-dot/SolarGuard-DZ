# SolarGuard-DZ — Full-Stack Energy & Solar PV Analytics Platform

**SolarGuard-DZ** is a complete Streamlit energy engineering, solar photovoltaic (PV) diagnostics, electrical load auditing, machine-learning forecasting, battery ESS sizing, and financial ROI platform calibrated for Algerian climatic zones (12 Wilayas from Oran & Algiers to Ghardaïa, Adrar & Tamanrasset) as well as any custom uploaded SCADA / smart-meter dataset.

---

## Core Modules & Capabilities

1. **Executive Overview & Algeria Solar Atlas (`Overview`)**
   - **Obsidian-Lime KPI Strip** (`#0B0C0A` / `#141613` / `#B6F500` / `#FF5A4F` / `Inter`) with compact number formatting (`1,234` / `12.5k` / `1.2M`), explicit units, `▲` lime / `▼` coral-red period-over-period delta pills, inline sparklines, and tooltips across all 6 KPIs.
   - **Spotlight Energy Bar Chart** (`Daily` / `Weekly` / `Monthly` / `Hourly`) highlighting the peak bar in Lime (`#B6F500`) with `%` change tooltips and flagging `|z-score| > 3` outliers, paired with a multi-channel dispatch & Battery SoC timeline.
   - **Supply Breakdown Donut** (total + unit in center) + **Signal Ledger** (`Capacity Factor`, `Load Factor`, `Self-Consumption`, `PR`, `CO₂ Avoided`).
   - **`Weekday × Hour` Demand Heatmap** with `Peak Window` and `After-18:00 Share` pills, **Data-Driven Automated Insights**, and an interactive **"Ask About Data"** telemetry Q&A panel.
   - Conservation-accurate **Source-to-Sink Sankey Energy Flow** diagram and **Algeria Solar Irradiation Atlas** across 12 Wilayas.

2. **Solar PV Physics & SolarGuard AI Diagnostics (`PV Performance & Guard`)**
   - **PV Conversion & Loss Waterfall**: Reconciles Theoretical STC Yield $\rightarrow$ Module Thermal Derating ($-0.40\%/^\circ\text{C}$) $\rightarrow$ Saharan Sand/Dust Soiling $\rightarrow$ Wiring & Inverter Efficiency $\rightarrow$ Clipping & Faults $\rightarrow$ Net AC Yield.
   - **Irradiance vs. AC Power Curve** colored by module cell temperature ($^\circ\text{C}$) with healthy physics envelope.
   - **SolarGuard Hybrid AI Anomaly Engine**: Combines `IsolationForest` multivariate detection with physical PV & load residual models to classify root-cause incidents (*PV String Dropout*, *Sand/Dust Soiling Surge*, *Inverter Thermal Derating*, *Off-Hours Baseload Surge*, *Peak Demand / Reactive Spike*) and quantify recoverable kWh & financial impact.

3. **Load Profile & Grid Demand Analysis (`Load & Grid Analysis`)**
   - Peak Demand ($\text{kW}$ & apparent $\text{kVA}$), Net Grid Peak shaving, Baseload P10, Load Factor (%), and Power Factor ($\cos \phi$).
   - **24-Hour $\times$ Monthly Consumption Heatmap** & **Load Duration Curve (LDC)** comparing gross facility load against net grid import.
   - **Algerian Workweek (`Sun–Thu`) vs. Weekend (`Fri–Sat`)** diurnal P10–P90 demand profiles.
   - **Time-of-Use (ToU)** tariff window breakdown (`Off-Peak`, `Shoulder`, `Evening Peak`) and **FFT Spectral Periodicity** analysis (`12h`, `24h`, `168h` harmonics).

4. **ML Forecasting & Battery ESS Sizing Lab (`ML Forecast & ESS Sim`)**
   - **Strictly Causal Probabilistic Forecaster + 7-Day Seasonal Baseline**: Trains `HistGradientBoostingRegressor` quantile models (`P10`, `P50`, `P90`) benchmarked against a causal **7-day (`168h`) seasonal-naive baseline** (`R²`, `MAE`, `RMSE`, skill vs 7-day baseline %, permutation importance) for 24h–168h ahead **Solar PV**, **Electrical Demand**, and **Joint Net Grid Import**.
   - **Prescriptive PV + Battery ESS Sizing & Dispatch Simulator**: Includes automatic engineering presets (*Balanced Self-Sufficiency*, *Peak Demand Shaving*, *Max Autarky / Near-Zero Export*) alongside manual controls for PV capacity ($\text{kWp}$), Battery storage ($\text{kWh}$), PCS power ($\text{kW}$), round-trip efficiency, and minimum SoC reserve.

5. **Financial ROI, Tariff Audit, Scenarios & 25-Year Cash Flow (`Financial ROI & Carbon`)**
   - Supports **Sonelgaz Medium-Voltage & Low-Voltage Time-of-Use tariffs (`DZD`)**, **USD (`$`)**, and **EUR (`€`)** with exact calendar-month proration reconciled across Executive KPIs and monthly bills.
   - Side-by-side **Architecture Scenario Benchmark** (`Grid-Only Baseline` vs. `Solar PV Only` vs. `Solar PV + Battery ESS`) alongside **Net CAPEX**, **25-Year NPV**, **IRR (%)**, **Simple & Discounted Payback**, **Pure Solar PV LCOE** vs. **Hybrid PV+ESS LCOE**, and monthly billing comparison.

6. **Data Studio, Schema Validator & 1-Click Audit Exports (`Data Studio & Export`)**
   - Upload any custom **CSV** or **Excel (`.xlsx`)** dataset with automatic column mapping, **schema & physics validator (`validate_telemetry_dataframe`)**, empty-state handling, and **1-click Sample Data** loader.
   - Descriptive percentile statistics, Pearson correlation heatmap, SCADA row inspector, and 1-click exports (also available directly in the sidebar):
     - **Binary Executive PDF Audit Report (`.pdf`)**
     - **Styled Multi-sheet Excel Audit Workbook (`.xlsx`)**
     - **Anomaly-Annotated Hourly CSV (`.csv`)**
     - **XSS-Safe Printable Executive HTML Report (`.html`)**
     - **Ready-to-Fill Sample CSV Upload Template (`.csv`)**

---

## Project Structure

```text
SolarGuard-DZ/
├── .streamlit/config.toml         # Server, CORS/iframe & executive CleanTech dark theme
├── app.py                         # Streamlit multi-page navigation entrypoint
├── requirements.txt               # Reproducible Python dependencies
├── pyproject.toml                 # Package metadata & pytest configuration
├── data/
│   └── sample_solarguard_oran_2026.csv
├── solarguard/
│   ├── config.py                  # 12-Wilaya solar atlas, facility presets, tariffs & EN/FR/AR i18n
│   ├── data_generator.py          # Physics-based 8,760h solar, load, ESS & fault generator
│   ├── data_loader.py             # Smart CSV/Excel ingestion, auto-mapper & unit normalizer
│   ├── analytics.py               # IEC 61724 KPIs, waterfall, LDC, ToU, FFT & ESS sizing
│   ├── anomaly.py                 # Hybrid physics + IsolationForest fault classifier
│   ├── forecasting.py             # Quantile HistGradientBoosting forecaster (P10/P50/P90)
│   ├── economics.py               # 25-yr CAPEX/OPEX cash flow, NPV, IRR, LCOE & monthly bills
│   ├── charts.py                  # Unified dark-mode CleanTech Plotly chart suite
│   ├── exporter.py                # Excel (.xlsx), CSV & Executive HTML report builders
│   ├── ui/                        # Modular UI context (__init__.py) & executive CSS (theme.py)
│   └── views/                     # Modular Streamlit page views (6 analytical modules)
└── tests/                         # Unit tests + Streamlit AppTest headless UI suite
```

---

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

## Running Tests

```bash
.venv/bin/pytest -v
```
