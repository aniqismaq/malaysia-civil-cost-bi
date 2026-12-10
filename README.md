# Malaysia Structural Cost Escalation, Regional Disparity & VOP Risk Monitor

An end-to-end **Civil & Structural Cost Intelligence** platform combining **DuckDB Kimball star-schema modeling** (18 business SQL queries, 20/20 KPI cross-engine reconciliation with `0.000000` variance), **BH-FDR hypothesis testing**, **unsupervised K-Means material risk clustering**, **4-fold rolling-origin BCI forecasting** with 2,000-path bootstrap intervals, **strictly causal trailing-24M supply-shock detection**, a **6-page Executive PDF report**, and **Power BI DAX + What-If VOP Simulator**—built entirely on **official Malaysian open data** from the Department of Statistics Malaysia (**OpenDOSM / JKR / CIDB**).

---

## Architecture & Pipeline

```text
OpenDOSM Storage (CSV, CC-BY-4.0) — 127,653 Official Monthly Records (2008–2026)
  ├── bci_building_peninsular.csv      (10,560 rows | 2008-07 to 2026-10)
  ├── bci_building_sabah_sarawak.csv   (12,342 rows | 2008-01 to 2026-10)
  ├── bci_civil_peninsular.csv         (41,497 rows | 2008-01 to 2026-10)
  └── bci_civil_sabah_sarawak.csv      (63,254 rows | 2008-01 to 2026-10)
          │
          ▼  [scripts/01_ingest_opendosm.py]     — Schema checks & SHA-256 manifest
          ▼  [scripts/02_build_warehouse.py]     — DuckDB Star Schema, 8 DQ assertions, 20-KPI reconciliation
          ▼  [scripts/03_statistical_analytics.py] — 6 BH-FDR tests, K-Means (k=4), 4-fold CV, causal shocks
          ▼  [scripts/04_visualizations_and_cover.py] — cover.png + 8 analytical charts + eda_summary.md
          ▼  [scripts/05_export_web_cube.py]     — 257.9 KB zero-wait JSON cube for portfolio web explorer
          ▼  [scripts/06_generate_executive_pdf.py] — 6-page ReportLab Executive PDF Report
```

---

## Key Verified Findings (`2008-01` to `2026-10`)

* **Structural BCI Escalation (Jan 2019 – Oct 2026):** Peninsular **Reinforced Concrete (RC)** climbed **`+25.52%`** (up to **`+35.36%`** max across sub-regions), outpacing Sabah RC (**`+21.01%`**) and Sarawak RC (**`+14.47%`**). Kruskal-Wallis confirms statistically significant structural system heterogeneity (`H6 q = 0.0096`).
* **East Malaysia Disparity & Geological Nuance (`H1–H3`, BH-FDR `q < 1e-60`):**
  * **High-Tensile Rebar (`steel_ht_16_25mm`):** Sabah pays **`RM 3,384.93/t`** (**`+27.93%`**) and Sarawak **`RM 3,040.73/t`** (**`+14.92%`**) vs Central Peninsular's `RM 2,645.90/t`.
  * **Quarry Granite (`granite_20mm`):** Sabah (**`+36.97%`**, `RM 75.33/t`) and Sarawak (**`+54.55%`**, `RM 85.00/t`) carry steep premiums over Central (`RM 55.00/t`).
  * **River Sand (`sand_river`):** While Sabah carries a **`+32.39%`** premium (`RM 109.79/t`), Sarawak trades **`-48.38%`** *cheaper* (`RM 42.81/t` vs `RM 82.93/t`), invalidating naive flat East Malaysia markups.
* **Unsupervised K-Means Material Risk Personas (`k=4`, `n=67`, Silhouette `0.4317`):** Isolated *Extreme Inflation & Quarry/Road Surge* (`crusher_run` `+151.90%`, `bitumen_60_70` `+88.41%` with `6.32%` MoM volatility, `sand_river` `+69.07%`) from *Moderate Structural Inflation* (`n=19`), *Low-Volatility / Deflationary Fixtures* (`n=40`), and *High-Volatility Tail-Shock Commodities* (`n=5`).
* **4-Fold Rolling-Origin BCI Forecasting (Nov 2026 – Apr 2027):** Benchmarking 6 models across 4 expanding 6-month folds (`Nov 2024 – Oct 2026`) proved **Naive** (`MASE 0.1577`, `MAPE 0.689%`, 6M 95% PI `100.60–110.32`) outperforms trended ETS on post-2023 stabilized Peninsular RC, whereas **Holt-Winters (Add/Add)** won East Malaysia RC (`MASE 0.3034`, `MAPE 0.629%`, 6M target `101.55`).
* **Fixed-Price Lump-Sum Tender Risk (`H4–H5`):** Across `15,786` 24-month RC & Steel Frame project starts, P90 escalation hit **`+16.75%`** overall (**`+19.09%`** during `2020–2022` starts, peaking at **`+60.56%`** in Pahang `2009-11`). Without a JKR VOP clause, a RM 50M lump-sum job suffers complete erosion of an 8% margin (`-0.59%` to `-1.65%` net margin at P90 stress).

---

## Single-Command Reproduction & Automated QA

```powershell
# Run full end-to-end pipeline (Ingest -> DuckDB -> Stats/ML -> Charts -> Web Cube -> PDF)
python run_pipeline.py

# Or reuse existing data/raw/*.csv files offline:
python run_pipeline.py --skip-ingest

# Launch the 6-page interactive Streamlit BI application locally:
streamlit run app.py

# Run all 17 automated integrity, reconciliation & Streamlit AppTest checks:
pytest -v
```

*(For Streamlit Community Cloud deployment, point the app entrypoint to `app.py` on branch `main`; `app.py` reads strictly from tracked `data/marts/*.csv`, `outputs/reports/*.json`, and `powerbi/*` artifacts.)*

---

## Repository Contents

* `app.py` & `.streamlit/config.toml` — 6-page Swiss-editorial Streamlit BI dashboard (verified via `AppTest`).
* `run_pipeline.py` — Single reproducible pipeline entrypoint.
* `sql/` — DuckDB Star Schema (`01_build_star_schema.sql`), window-function analytical marts (`02_analytical_marts.sql`), and **18 business SQL queries (`03_business_queries.sql`)**.
* `scripts/` — Modular ingestion, DuckDB warehouse + 20-KPI reconciliation, statistical/ML/forecasting engine, chart/cover/diagram generators, web cube exporter, and ReportLab PDF builder.
* `powerbi/` — Governed DAX Measure Catalog (`malaysia_civil_dax_measures.txt`) and Swiss-editorial Power BI theme (`malaysia_civil_theme.json`).
* `docs/` — [eda_summary.md](docs/eda_summary.md) & [powerbi_blueprint.md](docs/powerbi_blueprint.md).
* `outputs/` — `charts/` (cover + 9 PNGs incl. Power BI Assembly Pipeline diagram), `reports/` (Executive PDF, 20-KPI reconciliation ledger, stats JSONs), and `web/civil_interactive_cube.json`.
* `tests/` — `test_pipeline_integrity.py` (16 checks) + `test_streamlit_app.py` (6-page AppTest).

---

## Data Attribution & License

Sourced from the **Department of Statistics Malaysia (DOSM)** via [**OpenDOSM**](https://open.dosm.gov.my/data-catalogue) (`bci_building_peninsular`, `bci_building_sabah_sarawak`, `bci_civil_peninsular`, `bci_civil_sabah_sarawak`), compiled with **JKR** and **CIDB**, under **CC-BY-4.0**.
