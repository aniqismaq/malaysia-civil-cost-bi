"""Build DuckDB Star Schema warehouse, run 8 DQ checks, reconcile 20 KPIs, and export Power BI CSVs."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
MART_DIR = PROJECT_ROOT / "data" / "marts"
REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
DB_PATH = PROJECT_ROOT / "data" / "warehouse.duckdb"
SQL_DIR = PROJECT_ROOT / "sql"

STAGING_TABLES = [
    ("stg_bci_building_peninsular", RAW_DIR / "bci_building_peninsular.csv"),
    ("stg_bci_building_sabah_sarawak", RAW_DIR / "bci_building_sabah_sarawak.csv"),
    ("stg_bci_civil_peninsular", RAW_DIR / "bci_civil_peninsular.csv"),
    ("stg_bci_civil_sabah_sarawak", RAW_DIR / "bci_civil_sabah_sarawak.csv"),
]

EXPORT_TABLES = [
    "dim_date",
    "dim_region",
    "dim_building_category",
    "dim_material",
    "fact_bci_building",
    "fact_civil_prices",
    "mart_bci_trends",
    "mart_material_price_analytics",
    "mart_regional_spread",
    "mart_vop_escalation_scenarios",
]


def run_dq_checks(conn: duckdb.DuckDBPyConnection) -> None:
    """Execute 8 automated SQL data quality assertions and fail fast on any violation."""
    checks: list[tuple[str, str, int | float]] = [
        (
            "Row parity: fact_bci_building == sum of building staging tables",
            """
            SELECT ABS(
                (SELECT COUNT(*) FROM fact_bci_building) -
                ((SELECT COUNT(*) FROM stg_bci_building_peninsular) +
                 (SELECT COUNT(*) FROM stg_bci_building_sabah_sarawak))
            )
            """,
            0,
        ),
        (
            "Row parity: fact_civil_prices == sum of civil staging tables",
            """
            SELECT ABS(
                (SELECT COUNT(*) FROM fact_civil_prices) -
                ((SELECT COUNT(*) FROM stg_bci_civil_peninsular) +
                 (SELECT COUNT(*) FROM stg_bci_civil_sabah_sarawak))
            )
            """,
            0,
        ),
        (
            "Zero orphan FKs in fact_bci_building",
            """
            SELECT COUNT(*) FROM fact_bci_building f
            LEFT JOIN dim_date d ON f.date_key = d.date_key
            LEFT JOIN dim_building_category b ON f.building = b.building
            LEFT JOIN dim_region r ON f.region_name = r.region_name
            WHERE d.date_key IS NULL OR b.building IS NULL OR r.region_name IS NULL
            """,
            0,
        ),
        (
            "Zero orphan FKs in fact_civil_prices",
            """
            SELECT COUNT(*) FROM fact_civil_prices f
            LEFT JOIN dim_date d ON f.date_key = d.date_key
            LEFT JOIN dim_material m ON f.item = m.item
            LEFT JOIN dim_region r ON f.region_name = r.region_name
            WHERE d.date_key IS NULL OR m.item IS NULL OR r.region_name IS NULL
            """,
            0,
        ),
        (
            "Base period 2023-01-01 equals 100.0 for all building BCI rows",
            """
            SELECT COUNT(*) FROM fact_bci_building
            WHERE date_key = '2023-01-01'
              AND (ABS(index_excl_steel - 100.0) >= 0.01 OR ABS(index_incl_steel - 100.0) >= 0.01)
            """,
            0,
        ),
        (
            "Zero duplicate composite keys in fact_bci_building",
            """
            SELECT COUNT(*) FROM (
                SELECT date_key, building, region_name
                FROM fact_bci_building
                GROUP BY date_key, building, region_name
                HAVING COUNT(*) > 1
            ) t
            """,
            0,
        ),
        (
            "Zero duplicate composite keys in fact_civil_prices",
            """
            SELECT COUNT(*) FROM (
                SELECT date_key, item, region_name
                FROM fact_civil_prices
                GROUP BY date_key, item, region_name
                HAVING COUNT(*) > 1
            ) t
            """,
            0,
        ),
        (
            "Zero negative indices or negative prices",
            """
            SELECT
                (SELECT COUNT(*) FROM fact_bci_building
                 WHERE index_excl_steel < 0 OR (index_incl_steel IS NOT NULL AND index_incl_steel < 0))
                +
                (SELECT COUNT(*) FROM fact_civil_prices WHERE price < 0)
            """,
            0,
        ),
    ]

    for label, sql, expected in checks:
        actual = conn.execute(sql).fetchone()[0]
        if actual != expected:
            raise AssertionError(f"DQ CHECK FAILED [{label}]: expected {expected}, got {actual}")
        print(f"  [PASS] {label}")


def compute_pandas_raw_kpis() -> dict[str, float]:
    """Independently compute 20 headline KPIs directly from raw CSV files in Pure Pandas."""
    b_pen = pd.read_csv(RAW_DIR / "bci_building_peninsular.csv")
    b_ss = pd.read_csv(RAW_DIR / "bci_building_sabah_sarawak.csv")
    c_pen = pd.read_csv(RAW_DIR / "bci_civil_peninsular.csv")
    c_ss = pd.read_csv(RAW_DIR / "bci_civil_sabah_sarawak.csv")

    b_all = pd.concat([b_pen, b_ss], ignore_index=True)
    c_all = pd.concat([c_pen, c_ss], ignore_index=True)

    all_dates = set(b_all["date"]).union(set(c_all["date"]))
    all_regions = set(b_all["region"]).union(set(c_all["region"]))
    all_buildings = set(b_all["building"])
    all_items = set(c_all["item"])

    latest_bci_date = b_all["date"].max()
    latest_civ_date = c_all["date"].max()

    sabah_cities = {"Kota Kinabalu", "Sandakan", "Tawau"}
    sarawak_cities = {"Kuching", "Sibu", "Miri"}
    rc_buildings = {b for b in all_buildings if b.startswith("rc_")}
    rc_steel_buildings = {b for b in all_buildings if b.startswith("rc_") or b.startswith("steel_")}

    b_latest = b_all[b_all["date"] == latest_bci_date].copy()
    b_latest["spread"] = (b_latest["index_incl_steel"] - b_latest["index_excl_steel"]).round(4)

    c_latest = c_all[c_all["date"] == latest_civ_date]

    # Recompute 24-month forward VOP escalation identically from raw building series
    b_valid = b_all.dropna(subset=["index_incl_steel"]).sort_values(["building", "region", "date"]).copy()
    b_valid["idx_24m"] = b_valid.groupby(["building", "region"])["index_incl_steel"].shift(-24)
    b_rc_st = b_valid[b_valid["building"].isin(rc_steel_buildings)].dropna(subset=["idx_24m"]).copy()
    b_rc_st["esc_24m"] = (100.0 * (b_rc_st["idx_24m"] - b_rc_st["index_incl_steel"]) / b_rc_st["index_incl_steel"]).round(3)

    return {
        "fact_bci_building_row_count": float(len(b_all)),
        "fact_civil_prices_row_count": float(len(c_all)),
        "dim_date_row_count": float(len(all_dates)),
        "dim_region_row_count": float(len(all_regions)),
        "dim_building_category_row_count": float(len(all_buildings)),
        "dim_material_row_count": float(len(all_items)),
        "latest_bci_peninsular_rc_avg_incl_steel": float(
            b_latest[(~b_latest["region"].isin(sabah_cities | sarawak_cities)) & (b_latest["building"].isin(rc_buildings))]["index_incl_steel"].mean()
        ),
        "latest_bci_sabah_rc_avg_incl_steel": float(
            b_latest[(b_latest["region"].isin(sabah_cities)) & (b_latest["building"].isin(rc_buildings))]["index_incl_steel"].mean()
        ),
        "latest_bci_sarawak_rc_avg_incl_steel": float(
            b_latest[(b_latest["region"].isin(sarawak_cities)) & (b_latest["building"].isin(rc_buildings))]["index_incl_steel"].mean()
        ),
        "latest_bci_steel_impact_spread_avg": float(b_latest["spread"].mean()),
        "latest_peninsular_central_rebar_ht_16_25_rm": float(
            c_latest[(c_latest["item"] == "steel_ht_16_25mm") & (c_latest["region"] == "Central")]["price"].mean()
        ),
        "latest_sabah_rebar_ht_16_25_avg_rm": float(
            c_latest[(c_latest["item"] == "steel_ht_16_25mm") & (c_latest["region"].isin(sabah_cities))]["price"].mean()
        ),
        "latest_sarawak_rebar_ht_16_25_avg_rm": float(
            c_latest[(c_latest["item"] == "steel_ht_16_25mm") & (c_latest["region"].isin(sarawak_cities))]["price"].mean()
        ),
        "latest_peninsular_central_cement_rm": float(
            c_latest[(c_latest["item"] == "cement") & (c_latest["region"] == "Central")]["price"].mean()
        ),
        "latest_peninsular_central_granite_20mm_rm": float(
            c_latest[(c_latest["item"] == "granite_20mm") & (c_latest["region"] == "Central")]["price"].mean()
        ),
        "latest_sabah_granite_20mm_avg_rm": float(
            c_latest[(c_latest["item"] == "granite_20mm") & (c_latest["region"].isin(sabah_cities))]["price"].mean()
        ),
        "latest_sarawak_sand_river_avg_rm": float(
            c_latest[(c_latest["item"] == "sand_river") & (c_latest["region"].isin(sarawak_cities))]["price"].mean()
        ),
        "latest_peninsular_bitumen_60_70_rm": float(
            c_latest[(c_latest["item"] == "bitumen_60_70") & (c_latest["region"] == "Peninsular Malaysia")]["price"].mean()
        ),
        "vop_24m_rc_steel_p50_pct": float(np.quantile(b_rc_st["esc_24m"].to_numpy(), 0.50)),
        "vop_24m_rc_steel_p90_pct": float(np.quantile(b_rc_st["esc_24m"].to_numpy(), 0.90)),
    }


def compute_duckdb_kpis(conn: duckdb.DuckDBPyConnection) -> dict[str, float]:
    """Compute the identical 20 headline KPIs via DuckDB SQL."""
    queries = {
        "fact_bci_building_row_count": "SELECT COUNT(*) FROM fact_bci_building",
        "fact_civil_prices_row_count": "SELECT COUNT(*) FROM fact_civil_prices",
        "dim_date_row_count": "SELECT COUNT(*) FROM dim_date",
        "dim_region_row_count": "SELECT COUNT(*) FROM dim_region",
        "dim_building_category_row_count": "SELECT COUNT(*) FROM dim_building_category",
        "dim_material_row_count": "SELECT COUNT(*) FROM dim_material",
        "latest_bci_peninsular_rc_avg_incl_steel": """
            SELECT AVG(index_incl_steel) FROM mart_bci_trends
            WHERE date_key = (SELECT MAX(date_key) FROM mart_bci_trends)
              AND macro_region = 'Peninsular Malaysia'
              AND structural_system = 'Reinforced Concrete'
        """,
        "latest_bci_sabah_rc_avg_incl_steel": """
            SELECT AVG(index_incl_steel) FROM mart_bci_trends
            WHERE date_key = (SELECT MAX(date_key) FROM mart_bci_trends)
              AND macro_region = 'Sabah'
              AND structural_system = 'Reinforced Concrete'
        """,
        "latest_bci_sarawak_rc_avg_incl_steel": """
            SELECT AVG(index_incl_steel) FROM mart_bci_trends
            WHERE date_key = (SELECT MAX(date_key) FROM mart_bci_trends)
              AND macro_region = 'Sarawak'
              AND structural_system = 'Reinforced Concrete'
        """,
        "latest_bci_steel_impact_spread_avg": """
            SELECT AVG(steel_impact_spread) FROM mart_bci_trends
            WHERE date_key = (SELECT MAX(date_key) FROM mart_bci_trends)
        """,
        "latest_peninsular_central_rebar_ht_16_25_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'steel_ht_16_25mm' AND region_name = 'Central'
        """,
        "latest_sabah_rebar_ht_16_25_avg_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'steel_ht_16_25mm' AND macro_region = 'Sabah'
        """,
        "latest_sarawak_rebar_ht_16_25_avg_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'steel_ht_16_25mm' AND macro_region = 'Sarawak'
        """,
        "latest_peninsular_central_cement_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'cement' AND region_name = 'Central'
        """,
        "latest_peninsular_central_granite_20mm_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'granite_20mm' AND region_name = 'Central'
        """,
        "latest_sabah_granite_20mm_avg_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'granite_20mm' AND macro_region = 'Sabah'
        """,
        "latest_sarawak_sand_river_avg_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'sand_river' AND macro_region = 'Sarawak'
        """,
        "latest_peninsular_bitumen_60_70_rm": """
            SELECT AVG(price) FROM mart_material_price_analytics
            WHERE date_key = (SELECT MAX(date_key) FROM mart_material_price_analytics)
              AND item = 'bitumen_60_70' AND region_name = 'Peninsular Malaysia'
        """,
        "vop_24m_rc_steel_p50_pct": """
            SELECT QUANTILE_CONT(escalation_24m_pct, 0.50) FROM mart_vop_escalation_scenarios
            WHERE structural_system IN ('Reinforced Concrete', 'Steel Frame')
              AND escalation_24m_pct IS NOT NULL
        """,
        "vop_24m_rc_steel_p90_pct": """
            SELECT QUANTILE_CONT(escalation_24m_pct, 0.90) FROM mart_vop_escalation_scenarios
            WHERE structural_system IN ('Reinforced Concrete', 'Steel Frame')
              AND escalation_24m_pct IS NOT NULL
        """,
    }
    return {k: float(conn.execute(sql).fetchone()[0]) for k, sql in queries.items()}


def compute_mart_csv_kpis() -> dict[str, float]:
    """Compute the identical 20 headline KPIs from the exported Power BI mart CSVs."""
    dim_date = pd.read_csv(MART_DIR / "dim_date.csv")
    dim_region = pd.read_csv(MART_DIR / "dim_region.csv")
    dim_bldg = pd.read_csv(MART_DIR / "dim_building_category.csv")
    dim_mat = pd.read_csv(MART_DIR / "dim_material.csv")
    fact_bci = pd.read_csv(MART_DIR / "fact_bci_building.csv")
    fact_civ = pd.read_csv(MART_DIR / "fact_civil_prices.csv")
    mart_bci = pd.read_csv(MART_DIR / "mart_bci_trends.csv")
    mart_mat = pd.read_csv(MART_DIR / "mart_material_price_analytics.csv")
    mart_vop = pd.read_csv(MART_DIR / "mart_vop_escalation_scenarios.csv")

    b_latest = mart_bci[mart_bci["date_key"] == mart_bci["date_key"].max()]
    m_latest = mart_mat[mart_mat["date_key"] == mart_mat["date_key"].max()]
    v_rc_st = mart_vop[mart_vop["structural_system"].isin(["Reinforced Concrete", "Steel Frame"])].dropna(subset=["escalation_24m_pct"])

    return {
        "fact_bci_building_row_count": float(len(fact_bci)),
        "fact_civil_prices_row_count": float(len(fact_civ)),
        "dim_date_row_count": float(len(dim_date)),
        "dim_region_row_count": float(len(dim_region)),
        "dim_building_category_row_count": float(len(dim_bldg)),
        "dim_material_row_count": float(len(dim_mat)),
        "latest_bci_peninsular_rc_avg_incl_steel": float(
            b_latest[(b_latest["macro_region"] == "Peninsular Malaysia") & (b_latest["structural_system"] == "Reinforced Concrete")]["index_incl_steel"].mean()
        ),
        "latest_bci_sabah_rc_avg_incl_steel": float(
            b_latest[(b_latest["macro_region"] == "Sabah") & (b_latest["structural_system"] == "Reinforced Concrete")]["index_incl_steel"].mean()
        ),
        "latest_bci_sarawak_rc_avg_incl_steel": float(
            b_latest[(b_latest["macro_region"] == "Sarawak") & (b_latest["structural_system"] == "Reinforced Concrete")]["index_incl_steel"].mean()
        ),
        "latest_bci_steel_impact_spread_avg": float(b_latest["steel_impact_spread"].mean()),
        "latest_peninsular_central_rebar_ht_16_25_rm": float(
            m_latest[(m_latest["item"] == "steel_ht_16_25mm") & (m_latest["region_name"] == "Central")]["price"].mean()
        ),
        "latest_sabah_rebar_ht_16_25_avg_rm": float(
            m_latest[(m_latest["item"] == "steel_ht_16_25mm") & (m_latest["macro_region"] == "Sabah")]["price"].mean()
        ),
        "latest_sarawak_rebar_ht_16_25_avg_rm": float(
            m_latest[(m_latest["item"] == "steel_ht_16_25mm") & (m_latest["macro_region"] == "Sarawak")]["price"].mean()
        ),
        "latest_peninsular_central_cement_rm": float(
            m_latest[(m_latest["item"] == "cement") & (m_latest["region_name"] == "Central")]["price"].mean()
        ),
        "latest_peninsular_central_granite_20mm_rm": float(
            m_latest[(m_latest["item"] == "granite_20mm") & (m_latest["region_name"] == "Central")]["price"].mean()
        ),
        "latest_sabah_granite_20mm_avg_rm": float(
            m_latest[(m_latest["item"] == "granite_20mm") & (m_latest["macro_region"] == "Sabah")]["price"].mean()
        ),
        "latest_sarawak_sand_river_avg_rm": float(
            m_latest[(m_latest["item"] == "sand_river") & (m_latest["macro_region"] == "Sarawak")]["price"].mean()
        ),
        "latest_peninsular_bitumen_60_70_rm": float(
            m_latest[(m_latest["item"] == "bitumen_60_70") & (m_latest["region_name"] == "Peninsular Malaysia")]["price"].mean()
        ),
        "vop_24m_rc_steel_p50_pct": float(np.quantile(v_rc_st["escalation_24m_pct"].to_numpy(), 0.50)),
        "vop_24m_rc_steel_p90_pct": float(np.quantile(v_rc_st["escalation_24m_pct"].to_numpy(), 0.90)),
    }


def reconcile_kpis(conn: duckdb.DuckDBPyConnection) -> None:
    """Verify 20/20 KPI parity across DuckDB SQL, Pure Pandas (raw), and Power BI Mart CSVs."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    duck_kpis = compute_duckdb_kpis(conn)
    pd_kpis = compute_pandas_raw_kpis()
    csv_kpis = compute_mart_csv_kpis()

    records = []
    max_diff = 0.0
    passed = 0
    for name in duck_kpis:
        v_duck = duck_kpis[name]
        v_pd = pd_kpis[name]
        v_csv = csv_kpis[name]
        diff_pd = abs(v_duck - v_pd)
        diff_csv = abs(v_duck - v_csv)
        row_max = max(diff_pd, diff_csv)
        max_diff = max(max_diff, row_max)
        status = "PASS" if row_max <= 1e-6 else "FAIL"
        if status == "PASS":
            passed += 1
        records.append(
            {
                "kpi": name,
                "duckdb_sql": round(v_duck, 6),
                "pandas_raw": round(v_pd, 6),
                "mart_csv": round(v_csv, 6),
                "max_abs_diff": round(row_max, 9),
                "status": status,
            }
        )

    payload = {
        "reconciled_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_kpis": len(records),
        "passed_kpis": passed,
        "max_abs_variance": round(max_diff, 9),
        "overall_status": "PASS" if passed == len(records) else "FAIL",
        "kpis": records,
    }
    (REPORT_DIR / "kpi_reconciliation_report.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    lines = [
        "# Cross-Engine KPI Reconciliation Report (DuckDB SQL vs Pure Pandas vs Power BI Mart CSVs)",
        "",
        f"**Status:** `{payload['overall_status']}` ({passed} / {len(records)} KPIs reconciled)  ",
        f"**Max Absolute Variance:** `{max_diff:.6f}`  ",
        f"**Audited At (UTC):** `{payload['reconciled_at_utc']}`",
        "",
        "| KPI | DuckDB SQL | Pure Pandas (Raw) | Exported Mart CSV | Max Abs Diff | Status |",
        "| :--- | ---: | ---: | ---: | ---: | :---: |",
    ]
    for r in records:
        lines.append(
            f"| `{r['kpi']}` | {r['duckdb_sql']:,.4f} | {r['pandas_raw']:,.4f} | {r['mart_csv']:,.4f} | {r['max_abs_diff']:.6f} | {r['status']} |"
        )
    (REPORT_DIR / "kpi_reconciliation_report.md").write_text("\n".join(lines), encoding="utf-8")

    if passed != len(records):
        raise AssertionError(f"KPI Reconciliation failed: {passed}/{len(records)} passed (max diff={max_diff})")
    print(f"[RECON] {passed}/{len(records)} KPIs reconciled across DuckDB, Pandas & Mart CSVs (max diff={max_diff:.6f})")


def build_warehouse() -> None:
    """Load raw CSVs, build DuckDB warehouse, run 8 DQ checks, export CSVs, and reconcile 20 KPIs."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    MART_DIR.mkdir(parents=True, exist_ok=True)

    conn = duckdb.connect(str(DB_PATH))
    try:
        for table_name, csv_path in STAGING_TABLES:
            if not csv_path.exists():
                raise FileNotFoundError(f"Missing raw file: {csv_path}. Run 01_ingest_opendosm.py first.")
            posix_path = csv_path.as_posix().replace("'", "''")
            conn.execute(
                f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_csv_auto('{posix_path}', header=true)"
            )
            cnt = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            print(f"[STAGE] {table_name}: {cnt:,} rows loaded")

        for sql_file in ["01_build_star_schema.sql", "02_analytical_marts.sql"]:
            sql_text = (SQL_DIR / sql_file).read_text(encoding="utf-8")
            conn.execute(sql_text)
            print(f"[SQL] Executed {sql_file}")

        print("[DQ] Running 8 automated DuckDB SQL data quality assertions...")
        run_dq_checks(conn)
        print("ALL DATA QUALITY CHECKS PASSED")

        for table in EXPORT_TABLES:
            out_path = MART_DIR / f"{table}.csv"
            df_out = conn.execute(f"SELECT * FROM {table}").df()
            df_out.to_csv(out_path, index=False)
            print(f"[EXPORT] {table}.csv ({len(df_out):,} rows)")

        reconcile_kpis(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    build_warehouse()
