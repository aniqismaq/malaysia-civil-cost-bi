"""Export compact, zero-wait interactive web cube JSON (< 450 KB) for the Vercel portfolio app."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "warehouse.duckdb"
REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
WEB_OUT = PROJECT_ROOT / "outputs" / "web" / "civil_interactive_cube.json"


def _clean_json_value(obj: Any) -> Any:
    """Recursively convert NaN/Inf/NA and numpy scalars into RFC-8259 JSON-safe primitives."""
    if isinstance(obj, dict):
        return {k: _clean_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean_json_value(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        val = float(obj)
        return val if math.isfinite(val) else None
    if obj is pd.NA or obj is pd.NaT:
        return None
    try:
        if pd.isna(obj):
            return None
    except (TypeError, ValueError):
        pass
    return obj


def export_web_cube() -> None:
    """Assemble compact JSON cube from DuckDB marts and statistical JSON reports."""
    WEB_OUT.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        hyp = json.loads((REPORT_DIR / "hypothesis_testing_summary.json").read_text(encoding="utf-8"))
        km = json.loads((REPORT_DIR / "kmeans_material_clusters.json").read_text(encoding="utf-8"))
        fc = json.loads((REPORT_DIR / "forecast_summary.json").read_text(encoding="utf-8"))
        shocks = json.loads((REPORT_DIR / "causal_anomaly_summary.json").read_text(encoding="utf-8"))
        recon = json.loads((REPORT_DIR / "kpi_reconciliation_report.json").read_text(encoding="utf-8"))

        counts = conn.execute(
            """
            SELECT (SELECT COUNT(*) FROM fact_bci_building) AS bci_rows,
                   (SELECT COUNT(*) FROM fact_civil_prices) AS civil_rows,
                   (SELECT COUNT(*) FROM dim_region) AS regions_count,
                   (SELECT COUNT(*) FROM dim_building_category) AS buildings_count,
                   (SELECT COUNT(*) FROM dim_material) AS materials_count,
                   (SELECT MIN(date_key) FROM dim_date) AS min_date,
                   (SELECT MAX(date_key) FROM dim_date) AS max_date
            """
        ).df().iloc[0]

        # 1. BCI monthly series (2015-01 to latest) grouped by macro_region & structural_system
        bci_m = conn.execute(
            """
            SELECT SUBSTR(date_key, 1, 7) AS ym,
                   macro_region,
                   structural_system,
                   ROUND(AVG(index_incl_steel), 2) AS avg_incl,
                   ROUND(AVG(index_excl_steel), 2) AS avg_excl,
                   ROUND(AVG(steel_impact_spread), 2) AS avg_spread,
                   ROUND(AVG(yoy_pct_incl_steel), 2) AS avg_yoy,
                   ROUND(AVG(pct_change_vs_2019_jan), 2) AS avg_vs_2019
            FROM mart_bci_trends
            WHERE date_key >= '2015-01-01'
              AND index_incl_steel IS NOT NULL
            GROUP BY SUBSTR(date_key, 1, 7), macro_region, structural_system
            ORDER BY ym, macro_region, structural_system
            """
        ).df()

        macro_list = sorted(bci_m["macro_region"].unique().tolist())
        sys_list = sorted(bci_m["structural_system"].unique().tolist())
        macro_idx = {m: i for i, m in enumerate(macro_list)}
        sys_idx = {s: i for i, s in enumerate(sys_list)}

        bci_tuples = [
            [
                row["ym"],
                macro_idx[row["macro_region"]],
                sys_idx[row["structural_system"]],
                float(row["avg_incl"]),
                float(row["avg_excl"]),
                float(row["avg_spread"]) if pd.notna(row["avg_spread"]) else 0.0,
                float(row["avg_yoy"]) if pd.notna(row["avg_yoy"]) else None,
                float(row["avg_vs_2019"]) if pd.notna(row["avg_vs_2019"]) else None,
            ]
            for _, row in bci_m.iterrows()
        ]

        bci_cat_latest = conn.execute(
            """
            WITH ld AS (SELECT MAX(date_key) AS max_d FROM mart_bci_trends)
            SELECT m.macro_region,
                   m.structural_system,
                   m.category_label,
                   ROUND(AVG(m.index_incl_steel), 2) AS index_incl_steel,
                   ROUND(AVG(m.index_excl_steel), 2) AS index_excl_steel,
                   ROUND(AVG(m.steel_impact_spread), 2) AS steel_impact_spread,
                   ROUND(AVG(m.yoy_pct_incl_steel), 2) AS yoy_pct,
                   ROUND(AVG(m.pct_change_vs_2019_jan), 2) AS pct_vs_2019
            FROM mart_bci_trends m
            CROSS JOIN ld
            WHERE m.date_key = ld.max_d
            GROUP BY m.macro_region, m.structural_system, m.category_label
            ORDER BY m.macro_region, pct_vs_2019 DESC
            """
        ).df().to_dict(orient="records")

        # 2. East Malaysia vs Peninsular Regional Spread
        spread_latest = conn.execute(
            """
            WITH latest_item_reg AS (
                SELECT item, east_macro_region, MAX(date_key) AS snapshot_date
                FROM mart_regional_spread
                GROUP BY item, east_macro_region
            ),
            hist AS (
                SELECT item, east_macro_region, ROUND(AVG(east_premium_pct), 2) AS hist_avg_premium_pct
                FROM mart_regional_spread
                GROUP BY item, east_macro_region
            )
            SELECT s.item,
                   s.material_label,
                   s.material_group,
                   s.is_structural_core,
                   s.unit,
                   s.east_macro_region,
                   l.snapshot_date,
                   ROUND(AVG(s.peninsular_baseline_price), 2) AS peninsular_rm,
                   ROUND(AVG(s.east_price), 2) AS east_rm,
                   ROUND(AVG(s.price_diff_rm), 2) AS diff_rm,
                   ROUND(AVG(s.east_premium_pct), 2) AS latest_premium_pct,
                   h.hist_avg_premium_pct
            FROM mart_regional_spread s
            JOIN latest_item_reg l
              ON s.item = l.item AND s.east_macro_region = l.east_macro_region AND s.date_key = l.snapshot_date
            JOIN hist h
              ON s.item = h.item AND s.east_macro_region = h.east_macro_region
            GROUP BY s.item, s.material_label, s.material_group, s.is_structural_core,
                     s.unit, s.east_macro_region, l.snapshot_date, h.hist_avg_premium_pct
            ORDER BY s.is_structural_core DESC, ABS(latest_premium_pct) DESC
            """
        ).df().to_dict(orient="records")

        spotlight_monthly = conn.execute(
            """
            SELECT SUBSTR(date_key, 1, 7) AS ym,
                   item,
                   east_macro_region,
                   ROUND(AVG(peninsular_baseline_price), 2) AS pen_rm,
                   ROUND(AVG(east_price), 2) AS east_rm,
                   ROUND(AVG(east_premium_pct), 2) AS prem_pct
            FROM mart_regional_spread
            WHERE item IN ('steel_ht_16_25mm', 'cement', 'granite_20mm', 'sand_river', 'brc_a10', 'bitumen_60_70')
              AND date_key >= '2019-01-01'
            GROUP BY SUBSTR(date_key, 1, 7), item, east_macro_region
            ORDER BY item, east_macro_region, ym
            """
        ).df().to_dict(orient="records")

        # 3. VOP Escalation Matrix + Timeline
        vop_raw = conn.execute(
            """
            SELECT tender_start_date, tender_era_label, macro_region, structural_system,
                   escalation_12m_pct, escalation_24m_pct, escalation_36m_pct
            FROM mart_vop_escalation_scenarios
            WHERE escalation_12m_pct IS NOT NULL
            """
        ).df()

        vop_matrix = []
        for mr in ["All", "Peninsular Malaysia", "Sabah", "Sarawak"]:
            for ss in ["All", "Reinforced Concrete", "Steel Frame", "Timber"]:
                sub = vop_raw.copy()
                if mr != "All":
                    sub = sub[sub["macro_region"] == mr]
                if ss != "All":
                    sub = sub[sub["structural_system"] == ss]
                if sub.empty:
                    continue
                row_entry: dict[str, object] = {
                    "macro_region": mr,
                    "structural_system": ss,
                    "obs_24m": int(sub["escalation_24m_pct"].notna().sum()),
                }
                for h_col, tag in [("escalation_12m_pct", "12m"), ("escalation_24m_pct", "24m"), ("escalation_36m_pct", "36m")]:
                    arr = sub[h_col].dropna().to_numpy()
                    if len(arr) > 0:
                        row_entry[f"p50_{tag}"] = round(float(np.percentile(arr, 50)), 2)
                        row_entry[f"p75_{tag}"] = round(float(np.percentile(arr, 75)), 2)
                        row_entry[f"p90_{tag}"] = round(float(np.percentile(arr, 90)), 2)
                        row_entry[f"max_{tag}"] = round(float(np.max(arr)), 2)
                    else:
                        row_entry[f"p50_{tag}"] = None
                        row_entry[f"p75_{tag}"] = None
                        row_entry[f"p90_{tag}"] = None
                        row_entry[f"max_{tag}"] = None
                vop_matrix.append(row_entry)

        vop_era = conn.execute(
            """
            SELECT tender_era_label,
                   COUNT(*) AS obs,
                   ROUND(QUANTILE_CONT(escalation_24m_pct, 0.50), 2) AS p50_24m,
                   ROUND(QUANTILE_CONT(escalation_24m_pct, 0.90), 2) AS p90_24m,
                   ROUND(MAX(escalation_24m_pct), 2) AS max_24m
            FROM mart_vop_escalation_scenarios
            WHERE structural_system IN ('Reinforced Concrete', 'Steel Frame')
              AND escalation_24m_pct IS NOT NULL
            GROUP BY tender_era_label
            ORDER BY tender_era_label
            """
        ).df().to_dict(orient="records")

        vop_tl_df = (
            vop_raw[(vop_raw["structural_system"].isin(["Reinforced Concrete", "Steel Frame"])) & (vop_raw["escalation_24m_pct"].notna())]
            .groupby("tender_start_date", as_index=False)["escalation_24m_pct"]
            .agg(p50="median", p90=lambda s: float(np.percentile(s, 90)))
            .sort_values("tender_start_date")
        )
        vop_timeline = [
            [r["tender_start_date"][:7], round(float(r["p50"]), 2), round(float(r["p90"]), 2)]
            for _, r in vop_tl_df.iterrows()
        ]

        payload = {
            "meta": {
                "title": "Malaysia Civil & Structural Cost Intelligence Cube",
                "source": "Department of Statistics Malaysia (OpenDOSM / JKR / CIDB, CC-BY-4.0)",
                "bciRows": int(counts["bci_rows"]),
                "civilRows": int(counts["civil_rows"]),
                "totalRows": int(counts["bci_rows"] + counts["civil_rows"]),
                "regionsCount": int(counts["regions_count"]),
                "buildingsCount": int(counts["buildings_count"]),
                "materialsCount": int(counts["materials_count"]),
                "dateRange": f"{counts['min_date']} to {counts['max_date']}",
                "latestDate": str(counts["max_date"]),
                "reconStatus": recon["overall_status"],
                "reconPassed": int(recon["passed_kpis"]),
                "reconTotal": int(recon["total_kpis"]),
                "reconMaxDiff": float(recon["max_abs_variance"]),
            },
            "bciLookups": {
                "macroRegions": macro_list,
                "structuralSystems": sys_list,
            },
            "bciMonthly": bci_tuples,
            "bciCategoryLatest": bci_cat_latest,
            "regionalSpread": {
                "latestTable": spread_latest,
                "spotlightMonthly": spotlight_monthly,
            },
            "vopSummary": {
                "matrix": vop_matrix,
                "byEra": vop_era,
                "timeline24m": vop_timeline,
            },
            "statisticalLab": {
                "hypothesisTests": hyp["tests"],
                "kmeans": {
                    "selectedK": km["selected_k"],
                    "totalMaterials": km["total_materials_clustered"],
                    "kEvaluation": km["k_evaluation"],
                    "kruskalWallisPvals": km["kruskal_wallis_pvals"],
                    "clusters": km["clusters"],
                    "topMaterials": km["materials"][:30],
                },
                "causalShocks": {
                    "totalFlagged": shocks["total_shocks_flagged"],
                    "bciCount": shocks["bci_shocks_count"],
                    "materialCount": shocks["material_shocks_count"],
                    "topShocks": shocks["top_shocks"][:20],
                },
            },
            "forecastAndRecon": {
                "forecast": fc,
                "reconciliation": recon,
            },
        }

        clean_payload = _clean_json_value(payload)
        WEB_OUT.write_text(json.dumps(clean_payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")
        size_kb = WEB_OUT.stat().st_size / 1024.0
        print(f"[WEB] Exported {WEB_OUT} ({size_kb:.1f} KB)")
    finally:
        conn.close()


if __name__ == "__main__":
    export_web_cube()
