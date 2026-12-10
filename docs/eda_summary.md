# Malaysia Civil & Structural Cost Intelligence — Verified EDA & Statistical Summary

**Data Source:** Department of Statistics Malaysia (OpenDOSM / JKR / CIDB), CC-BY-4.0  
**Warehouse Coverage:** `22,902` building BCI rows (`latest: 2026-10-01`), `104,751` civil material price rows (`latest: 2026-10-01`), across `18` regions, `10` building categories, and `78` materials.  
**Audit Reconciliation:** `20/20` KPIs reconciled (`max abs diff = 0.000000`).

---

## 1. Cumulative Building BCI Escalation (Jan 2019 to 2026-10-01)

| macro_region | structural_system | avg_latest_bci | avg_pct_vs_jan2019 | max_pct_vs_jan2019 |
| --- | --- | --- | --- | --- |
| Peninsular Malaysia | Timber | 111.14 | +33.31% | +39.95% |
| Peninsular Malaysia | Reinforced Concrete | 105.73 | +25.52% | +35.36% |
| Sabah | Reinforced Concrete | 102.03 | +21.01% | +33.33% |
| Sabah | Steel Frame | 99.15 | +16.11% | +25.65% |
| Sabah | Timber | 104.35 | +14.51% | +20.82% |
| Sarawak | Timber | 104.63 | +22.82% | +32.17% |
| Sarawak | Steel Frame | 99.63 | +16.28% | +21.05% |
| Sarawak | Reinforced Concrete | 99.89 | +14.47% | +21.63% |

---

## 2. East Malaysia vs. Peninsular Baseline Price Premiums (Core Structural Materials)

| item | unit | east_macro_region | snapshot_date | latest_peninsular_rm | latest_east_rm | latest_premium_pct | hist_avg_premium_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bitumen_60_70 | RM per tonne | Sabah | 2026-09-01 | RM 3,525.00 | RM 3,800.00 | +7.80% | +10.49% |
| bitumen_60_70 | RM per tonne | Sarawak | 2026-09-01 | RM 3,525.00 | RM 3,780.00 | +7.23% | -0.24% |
| brc_a10 | RM per kg | Sabah | 2026-10-01 | RM 4.61 | RM 4.67 | +1.35% | +40.68% |
| brc_a10 | RM per kg | Sarawak | 2026-10-01 | RM 4.61 | RM 4.12 | -10.48% | +43.40% |
| cement | RM per 50kg bag | Sabah | 2026-10-01 | RM 25.15 | RM 25.38 | +0.93% | +10.57% |
| cement | RM per 50kg bag | Sarawak | 2026-10-01 | RM 25.15 | RM 26.83 | +6.69% | +7.87% |
| granite_20mm | RM per tonne | Sabah | 2026-10-01 | RM 55.00 | RM 75.33 | +36.97% | +89.74% |
| granite_20mm | RM per tonne | Sarawak | 2026-10-01 | RM 55.00 | RM 85.00 | +54.55% | +25.81% |
| sand_river | RM per tonne | Sabah | 2026-10-01 | RM 82.93 | RM 109.79 | +32.39% | +16.29% |
| sand_river | RM per tonne | Sarawak | 2026-10-01 | RM 82.93 | RM 42.81 | -48.38% | -33.73% |
| steel_ht_16_25mm | RM per tonne | Sabah | 2026-10-01 | RM 2,645.90 | RM 3,384.93 | +27.93% | +15.56% |
| steel_ht_16_25mm | RM per tonne | Sarawak | 2026-10-01 | RM 2,645.90 | RM 3,040.73 | +14.92% | +13.94% |

---

## 3. Unsupervised K-Means Material Risk Personas (k=4, n=67)

| cluster_name | material_count | mean_cum_inf_pct | mean_mom_vol_pct | mean_max_drawdown_pct | mean_post23_drift_pct |
| --- | --- | --- | --- | --- | --- |
| Extreme Inflation & Quarry/Road Surge | 3 | 103.12 | 4.78 | 20.45 | 71.21 |
| Moderate Structural Inflation | 19 | 43.61 | 2.31 | 7.33 | 26.19 |
| Low-Volatility / Deflationary Fixtures | 40 | 26.32 | 3.17 | 16.81 | 2.45 |
| High-Volatility & Tail-Shock Commodities | 5 | 1.01 | 4.19 | 31.93 | -12.99 |

---

## 4. Formal Hypothesis Tests (Benjamini-Hochberg FDR Corrected)

| test_id | method | effect_size | ci_95 | q_value_bh_fdr | significant_fdr_05 |
| --- | --- | --- | --- | --- | --- |
| H1 | Paired monthly t-test + 1,000-resample Bootstrap 95% CI | +RM 361.38/t (+14.75% avg) | [+RM 334.91, +RM 387.56] | 1.828e-73 | True |
| H2 | Paired monthly t-test + 1,000-resample Bootstrap 95% CI | +RM 19.64/t (+64.97% avg) | [+RM 19.14, +RM 20.11] | 1.205e-167 | True |
| H3 | Paired monthly t-test + 1,000-resample Bootstrap 95% CI | RM -18.57/t (-33.73% avg) | [RM -20.13, RM -17.07] | 5.359e-64 | True |
| H4 | Mann-Whitney U + Bootstrap 95% CI on median diff | +8.79 pp median 24M escalation | [+8.35 pp, +9.20 pp] | 1.063e-280 | True |
| H5 | Mann-Whitney U + Bootstrap 95% CI on median diff | -11.88 pp median 24M shift | [-12.31 pp, -11.41 pp] | 0.000e+00 | True |
| H6 | Kruskal-Wallis H-test across structural systems | RC 21.6% vs Steel 16.2% vs Timber 26.4% | Non-parametric omnibus test | 9.591e-03 | True |

---

## 5. 4-Fold Expanding-Window Rolling-Origin BCI Forecast (Nov 2026 – Apr 2027)

* **Peninsular RC Winner:** `Naive` — 4-fold CV MASE `0.1577`, MAPE `0.689%`, 6M Target `105.73` (95% PI `100.6–110.32`).
* **East Malaysia RC Winner:** `Holt-Winters (Add/Add)` — 4-fold CV MASE `0.3034`, MAPE `0.629%`, 6M Target `101.55` (95% PI `97.36–105.83`).

---

## 6. Strictly Causal Shock Monitor & VOP 24-Month Exposure

* **Causal Shocks Flagged:** `113` (`32` Building BCI, `81` Civil Materials) via trailing 24M median/MAD (`|z| >= 3.5`).
* **Peak Single-Window VOP Exposure:** `Single-Storey RC Building` in `Pahang` starting `2009-11-01` (`+60.56%`).

| scope | obs | p50_24m | p90_24m | max_24m |
| --- | --- | --- | --- | --- |
| All RC & Steel Frame (2008-2024 starts) | 15786 | +2.77% | +16.75% | +60.56% |
| Peninsular Malaysia | 6876 | +6.40% | +21.45% | +60.56% |
| Sabah | 4752 | +0.99% | +11.16% | +46.48% |
| Sarawak | 4158 | +1.84% | +10.88% | +25.40% |
