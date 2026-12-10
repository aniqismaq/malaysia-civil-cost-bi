"""Automated integrity, reconciliation, statistical-invariant, and deliverable tests."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse.duckdb"
MART_DIR = ROOT / "data" / "marts"
REPORT_DIR = ROOT / "outputs" / "reports"
CHART_DIR = ROOT / "outputs" / "charts"
WEB_CUBE = ROOT / "outputs" / "web" / "civil_interactive_cube.json"


def test_01_duckdb_warehouse_exists():
    assert DB_PATH.exists(), "DuckDB warehouse missing"
    assert DB_PATH.stat().st_size > 100_000


def test_02_row_parity_building_and_civil():
    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        b_diff = conn.execute(
            """
            SELECT ABS((SELECT COUNT(*) FROM fact_bci_building) -
                       ((SELECT COUNT(*) FROM stg_bci_building_peninsular) +
                        (SELECT COUNT(*) FROM stg_bci_building_sabah_sarawak)))
            """
        ).fetchone()[0]
        c_diff = conn.execute(
            """
            SELECT ABS((SELECT COUNT(*) FROM fact_civil_prices) -
                       ((SELECT COUNT(*) FROM stg_bci_civil_peninsular) +
                        (SELECT COUNT(*) FROM stg_bci_civil_sabah_sarawak)))
            """
        ).fetchone()[0]
        assert b_diff == 0
        assert c_diff == 0
    finally:
        conn.close()


def test_03_zero_orphan_foreign_keys():
    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        orphan_b = conn.execute(
            """
            SELECT COUNT(*) FROM fact_bci_building f
            LEFT JOIN dim_date d ON f.date_key = d.date_key
            LEFT JOIN dim_building_category b ON f.building = b.building
            LEFT JOIN dim_region r ON f.region_name = r.region_name
            WHERE d.date_key IS NULL OR b.building IS NULL OR r.region_name IS NULL
            """
        ).fetchone()[0]
        orphan_c = conn.execute(
            """
            SELECT COUNT(*) FROM fact_civil_prices f
            LEFT JOIN dim_date d ON f.date_key = d.date_key
            LEFT JOIN dim_material m ON f.item = m.item
            LEFT JOIN dim_region r ON f.region_name = r.region_name
            WHERE d.date_key IS NULL OR m.item IS NULL OR r.region_name IS NULL
            """
        ).fetchone()[0]
        assert orphan_b == 0
        assert orphan_c == 0
    finally:
        conn.close()


def test_04_jan_2023_rebase_invariant():
    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        bad = conn.execute(
            """
            SELECT COUNT(*) FROM fact_bci_building
            WHERE date_key = '2023-01-01'
              AND (ABS(index_excl_steel - 100.0) >= 0.01 OR ABS(index_incl_steel - 100.0) >= 0.01)
            """
        ).fetchone()[0]
        assert bad == 0
    finally:
        conn.close()


def test_05_zero_duplicate_keys_and_negative_values():
    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        dup_b = conn.execute(
            "SELECT COUNT(*) FROM (SELECT date_key, building, region_name FROM fact_bci_building GROUP BY 1,2,3 HAVING COUNT(*) > 1) t"
        ).fetchone()[0]
        dup_c = conn.execute(
            "SELECT COUNT(*) FROM (SELECT date_key, item, region_name FROM fact_civil_prices GROUP BY 1,2,3 HAVING COUNT(*) > 1) t"
        ).fetchone()[0]
        neg = conn.execute(
            """
            SELECT (SELECT COUNT(*) FROM fact_bci_building WHERE index_excl_steel < 0 OR (index_incl_steel IS NOT NULL AND index_incl_steel < 0))
                 + (SELECT COUNT(*) FROM fact_civil_prices WHERE price < 0)
            """
        ).fetchone()[0]
        assert dup_b == 0
        assert dup_c == 0
        assert neg == 0
    finally:
        conn.close()


def test_06_all_18_business_queries_run_cleanly():
    sql_path = ROOT / "sql" / "03_business_queries.sql"
    stmts = [
        s.strip()
        for s in sql_path.read_text(encoding="utf-8").split(";")
        if s.strip() and not all(l.strip().startswith("--") or not l.strip() for l in s.strip().splitlines())
    ]
    assert len(stmts) == 18
    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        for stmt in stmts:
            df = conn.execute(stmt).df()
            assert not df.empty
    finally:
        conn.close()


def test_07_20_kpi_cross_engine_reconciliation():
    recon = json.loads((REPORT_DIR / "kpi_reconciliation_report.json").read_text(encoding="utf-8"))
    assert recon["overall_status"] == "PASS"
    assert recon["total_kpis"] == 20
    assert recon["passed_kpis"] == 20
    assert recon["max_abs_variance"] <= 1e-6


def test_08_all_10_mart_csv_exports_exist():
    expected = [
        "dim_date.csv",
        "dim_region.csv",
        "dim_building_category.csv",
        "dim_material.csv",
        "fact_bci_building.csv",
        "fact_civil_prices.csv",
        "mart_bci_trends.csv",
        "mart_material_price_analytics.csv",
        "mart_regional_spread.csv",
        "mart_vop_escalation_scenarios.csv",
    ]
    for name in expected:
        p = MART_DIR / name
        assert p.exists(), f"Missing mart export {name}"
        assert len(pd.read_csv(p, nrows=5)) > 0


def test_09_hypothesis_tests_and_bh_fdr_bounds():
    hyp = json.loads((REPORT_DIR / "hypothesis_testing_summary.json").read_text(encoding="utf-8"))
    assert hyp["total_tests"] == 6
    assert hyp["significant_count"] == 6
    for t in hyp["tests"]:
        assert 0.0 <= t["p_value"] <= 1.0
        assert 0.0 <= t["q_value_bh_fdr"] <= 1.0
        assert t["q_value_bh_fdr"] >= t["p_value"] - 1e-12


def test_10_kmeans_clusters_and_separation_pvals():
    km = json.loads((REPORT_DIR / "kmeans_material_clusters.json").read_text(encoding="utf-8"))
    assert km["total_materials_clustered"] >= 50
    assert km["selected_k"] in (3, 4)
    assert len(km["clusters"]) == km["selected_k"]
    for feat, pval in km["kruskal_wallis_pvals"].items():
        assert pval < 0.05, f"Feature {feat} failed cluster separation test: p={pval}"


def test_11_forecast_4fold_cv_and_pi_ordering():
    fc = json.loads((REPORT_DIR / "forecast_summary.json").read_text(encoding="utf-8"))
    for key in ("peninsular_rc", "east_my_rc"):
        s = fc["series"][key]
        assert len(s["model_benchmark"]) == 6
        assert s["winner_cv_mase"] < 1.0
        fut = [pt for pt in s["series_points"] if pt["record_type"] == "forecast"]
        assert len(fut) == 6
        for pt in fut:
            assert pt["lower_95"] <= pt["lower_80"] <= pt["forecast"] <= pt["upper_80"] <= pt["upper_95"]


def test_12_causal_shock_detector_non_empty():
    shocks = json.loads((REPORT_DIR / "causal_anomaly_summary.json").read_text(encoding="utf-8"))
    assert shocks["total_shocks_flagged"] > 20
    assert shocks["bci_shocks_count"] > 0
    assert shocks["material_shocks_count"] > 0
    for s in shocks["top_shocks"]:
        assert abs(s["causal_modified_z"]) >= 3.5


def test_13_web_cube_json_schema_and_size():
    assert WEB_CUBE.exists()
    size_bytes = WEB_CUBE.stat().st_size
    assert size_bytes < 1_000_000, f"Web cube too large: {size_bytes} bytes"
    def _reject_non_rfc_constant(c: str) -> None:
        raise ValueError(f"Invalid non-RFC-8259 JSON constant: {c}")

    cube = json.loads(WEB_CUBE.read_text(encoding="utf-8"), parse_constant=_reject_non_rfc_constant)
    for key in ("meta", "bciLookups", "bciMonthly", "bciCategoryLatest", "regionalSpread", "vopSummary", "statisticalLab", "forecastAndRecon"):
        assert key in cube
    assert cube["meta"]["reconPassed"] == 20


def test_14_all_9_charts_exist_and_non_empty():
    expected_charts = [
        "cover.png",
        "01_bci_structural_escalation.png",
        "02_east_vs_peninsular_premium.png",
        "03_material_kmeans_risk_clusters.png",
        "04_hypothesis_tests_ci.png",
        "05_bci_forecast_4fold_cv.png",
        "06_causal_shock_anomaly_monitor.png",
        "07_vop_24m_margin_erosion.png",
        "08_steel_impact_spread_regimes.png",
    ]
    for c in expected_charts:
        p = CHART_DIR / c
        assert p.exists(), f"Missing chart {c}"
        assert p.stat().st_size > 50_000


def test_15_executive_pdf_report_exists():
    pdf = REPORT_DIR / "Malaysia_Civil_Cost_Executive_Report.pdf"
    assert pdf.exists()
    assert pdf.stat().st_size > 200_000


def test_16_eda_summary_no_nans():
    eda = (ROOT / "docs" / "eda_summary.md").read_text(encoding="utf-8")
    assert "nan" not in eda.lower()
    assert "20/20" in eda
