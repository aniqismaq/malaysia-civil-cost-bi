"""Malaysia Civil & Structural Cost Intelligence — 6-Page Streamlit BI Application.

Reads strictly from git-tracked CSV marts (`data/marts/*.csv`), statistical JSON reports
(`outputs/reports/*.json`), and Power BI governance artifacts (`powerbi/*`) for seamless
deployment on Streamlit Community Cloud.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
MART_DIR = ROOT / "data" / "marts"
REPORT_DIR = ROOT / "outputs" / "reports"
POWERBI_DIR = ROOT / "powerbi"
DOCS_DIR = ROOT / "docs"

INK = "#111827"
SLATE = "#64748B"
CANVAS = "#F5F3EE"
SURFACE = "#FFFFFF"
NAVY = "#1F4E78"
ORANGE = "#C2410C"
TEAL = "#0F766E"
PURPLE = "#6D28D9"

st.set_page_config(
    page_title="Malaysia Civil & Structural Cost Intelligence",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .stMetric {
        background-color: #FFFFFF;
        border: 1px solid rgba(17, 24, 39, 0.14);
        padding: 14px 16px;
        border-radius: 2px;
      }
      div[data-testid="stSidebar"] {
        border-right: 1px solid rgba(17, 24, 39, 0.12);
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_marts() -> dict[str, pd.DataFrame]:
    return {
        "bci_trends": pd.read_csv(MART_DIR / "mart_bci_trends.csv"),
        "mat_analytics": pd.read_csv(MART_DIR / "mart_material_price_analytics.csv"),
        "regional_spread": pd.read_csv(MART_DIR / "mart_regional_spread.csv"),
        "vop": pd.read_csv(MART_DIR / "mart_vop_escalation_scenarios.csv"),
    }


@st.cache_data
def load_reports() -> dict[str, dict]:
    return {
        "hyp": json.loads((REPORT_DIR / "hypothesis_testing_summary.json").read_text(encoding="utf-8")),
        "kmeans": json.loads((REPORT_DIR / "kmeans_material_clusters.json").read_text(encoding="utf-8")),
        "forecast": json.loads((REPORT_DIR / "forecast_summary.json").read_text(encoding="utf-8")),
        "shocks": json.loads((REPORT_DIR / "causal_anomaly_summary.json").read_text(encoding="utf-8")),
        "recon": json.loads((REPORT_DIR / "kpi_reconciliation_report.json").read_text(encoding="utf-8")),
    }


@st.cache_data
def load_powerbi_artifacts() -> dict[str, str]:
    return {
        "dax": (POWERBI_DIR / "measures" / "malaysia_civil_dax_measures.txt").read_text(encoding="utf-8"),
        "theme": (POWERBI_DIR / "theme" / "malaysia_civil_theme.json").read_text(encoding="utf-8"),
        "blueprint": (DOCS_DIR / "powerbi_blueprint.md").read_text(encoding="utf-8"),
    }


def apply_swiss_layout(fig: go.Figure, height: int = 430) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(color=INK, family="Inter, Segoe UI, sans-serif", size=12),
        margin=dict(l=48, r=24, t=54, b=42),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    )
    fig.update_xaxes(gridcolor="rgba(100,116,139,0.18)", zerolinecolor="rgba(17,24,39,0.25)")
    fig.update_yaxes(gridcolor="rgba(100,116,139,0.18)", zerolinecolor="rgba(17,24,39,0.25)")
    return fig


def render_page_1_executive_pulse(marts: dict[str, pd.DataFrame], reports: dict[str, dict]) -> None:
    st.title("01 / Executive Cost Pulse & Structural BCI Inflation")
    st.caption("Official OpenDOSM / JKR / CIDB Building Materials Cost Index (Base: Jan 2023 = 100)")

    bci = marts["bci_trends"]
    recon = reports["recon"]
    latest_date = bci["date_key"].max()

    c1, c2, c3 = st.columns(3)
    with c1:
        regions = ["All Malaysia"] + sorted(bci["macro_region"].unique().tolist())
        sel_reg = st.selectbox("Macro Region", regions, index=0, key="p1_reg")
    with c2:
        systems = ["All Systems"] + sorted(bci["structural_system"].unique().tolist())
        sel_sys = st.selectbox("Structural System", systems, index=1 if "Reinforced Concrete" in systems else 0, key="p1_sys")
    with c3:
        min_year = st.slider("Start Year", 2009, 2025, 2018, key="p1_yr")

    sub = bci[bci["year"] >= min_year].copy()
    if sel_reg != "All Malaysia":
        sub = sub[sub["macro_region"] == sel_reg]
    if sel_sys != "All Systems":
        sub = sub[sub["structural_system"] == sel_sys]

    latest_sub = sub[sub["date_key"] == latest_date]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Latest BCI (Incl. Steel)", f"{latest_sub['index_incl_steel'].mean():.2f}", f"{latest_sub['yoy_pct_incl_steel'].mean():+.2f}% YoY")
    k2.metric("Escalation vs Jan 2019", f"{latest_sub['pct_change_vs_2019_jan'].mean():+.2f}%", f"Snapshot: {latest_date}")
    k3.metric("Steel Impact Spread", f"{latest_sub['steel_impact_spread'].mean():+.2f}", "Incl. Steel minus Excl. Steel")
    k4.metric("KPI Audit Parity", f"{recon['passed_kpis']}/{recon['total_kpis']} PASS", f"Max Var: {recon['max_abs_variance']:.6f}")

    ts = (
        sub.dropna(subset=["index_incl_steel"])
        .groupby("date_key", as_index=False)[["index_incl_steel", "index_excl_steel"]]
        .mean()
        .sort_values("date_key")
    )
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ts["date_key"], y=ts["index_incl_steel"], name="BCI (Incl. Steel)", line=dict(color=NAVY, width=2.6)))
    fig.add_trace(go.Scatter(x=ts["date_key"], y=ts["index_excl_steel"], name="BCI (Excl. Steel)", line=dict(color=SLATE, width=2.0, dash="dash")))
    fig.add_hline(y=100.0, line_dash="dot", line_color=INK, annotation_text="Jan 2023 = 100")
    fig.update_layout(title=f"Monthly Building BCI Trajectory ({sel_reg} · {sel_sys})", yaxis_title="BCI Index")
    st.plotly_chart(apply_swiss_layout(fig), use_container_width=True)

    cat_latest = (
        latest_sub.dropna(subset=["pct_change_vs_2019_jan"])
        .groupby(["macro_region", "category_label"], as_index=False)[["index_incl_steel", "pct_change_vs_2019_jan", "yoy_pct_incl_steel"]]
        .mean()
        .sort_values("pct_change_vs_2019_jan", ascending=True)
    )
    fig_bar = px.bar(
        cat_latest,
        x="pct_change_vs_2019_jan",
        y="category_label",
        color="macro_region",
        barmode="group",
        orientation="h",
        color_discrete_map={"Peninsular Malaysia": NAVY, "Sabah": ORANGE, "Sarawak": TEAL},
        title=f"Cumulative Escalation vs Jan 2019 by Building Category ({latest_date})",
        labels={"pct_change_vs_2019_jan": "Escalation vs Jan 2019 (%)", "category_label": ""},
    )
    st.plotly_chart(apply_swiss_layout(fig_bar, height=460), use_container_width=True)


def render_page_2_regional_disparity(marts: dict[str, pd.DataFrame]) -> None:
    st.title("02 / East Malaysia vs. Peninsular Price Disparity")
    st.caption("Monthly transaction unit prices comparing Sabah & Sarawak against Peninsular baselines (Central / Peninsular Malaysia)")

    spread = marts["regional_spread"]
    c1, c2, c3 = st.columns(3)
    with c1:
        east_reg = st.selectbox("East Malaysia Region", ["All (Sabah & Sarawak)", "Sabah", "Sarawak"], key="p2_reg")
    with c2:
        groups = ["All Groups"] + sorted(spread["material_group"].unique().tolist())
        sel_grp = st.selectbox("Material Group", groups, key="p2_grp")
    with c3:
        core_only = st.checkbox("Core Structural Materials Only", value=True, key="p2_core")

    sub = spread.copy()
    if east_reg != "All (Sabah & Sarawak)":
        sub = sub[sub["east_macro_region"] == east_reg]
    if sel_grp != "All Groups":
        sub = sub[sub["material_group"] == sel_grp]
    if core_only:
        sub = sub[sub["is_structural_core"] == 1]

    spotlight = ["steel_ht_16_25mm", "cement", "granite_20mm", "sand_river", "brc_a10", "bitumen_60_70"]
    sp_sub = spread[spread["item"].isin(spotlight)]
    ld = sp_sub.groupby(["item", "east_macro_region"], as_index=False)["date_key"].max().rename(columns={"date_key": "ld"})
    snap = (
        sp_sub.merge(ld, left_on=["item", "east_macro_region", "date_key"], right_on=["item", "east_macro_region", "ld"])
        .groupby(["item", "east_macro_region"], as_index=False)["east_premium_pct"]
        .mean()
    )
    fig_sp = px.bar(
        snap,
        x="east_premium_pct",
        y="item",
        color="east_macro_region",
        barmode="group",
        orientation="h",
        color_discrete_map={"Sabah": ORANGE, "Sarawak": TEAL},
        title="Core Structural Materials: Latest Price Premium vs. Peninsular Baseline (%)",
        labels={"east_premium_pct": "Premium vs Peninsular (%)", "item": ""},
    )
    fig_sp.add_vline(x=0.0, line_color=INK, line_width=1.2)
    st.plotly_chart(apply_swiss_layout(fig_sp, height=400), use_container_width=True)

    avail_items = sorted(sub["item"].unique().tolist())
    if avail_items:
        default_idx = avail_items.index("steel_ht_16_25mm") if "steel_ht_16_25mm" in avail_items else 0
        sel_item = st.selectbox("Inspect Historical Price Trajectory (RM)", avail_items, index=default_idx, key="p2_item")
        item_ts = (
            spread[spread["item"] == sel_item]
            .groupby(["date_key", "east_macro_region"], as_index=False)[["east_price", "peninsular_baseline_price"]]
            .mean()
            .sort_values("date_key")
        )
        fig_ts = go.Figure()
        pen_line = item_ts.groupby("date_key", as_index=False)["peninsular_baseline_price"].mean()
        fig_ts.add_trace(go.Scatter(x=pen_line["date_key"], y=pen_line["peninsular_baseline_price"], name="Peninsular Baseline", line=dict(color=NAVY, width=2.4)))
        for er, col in [("Sabah", ORANGE), ("Sarawak", TEAL)]:
            s_er = item_ts[item_ts["east_macro_region"] == er]
            if not s_er.empty:
                fig_ts.add_trace(go.Scatter(x=s_er["date_key"], y=s_er["east_price"], name=er, line=dict(color=col, width=2.0)))
        fig_ts.update_layout(title=f"Unit Price Trajectory: {sel_item}", yaxis_title="Price (RM)")
        st.plotly_chart(apply_swiss_layout(fig_ts, height=380), use_container_width=True)

    ld_all = sub.groupby(["item", "east_macro_region"], as_index=False)["date_key"].max().rename(columns={"date_key": "snapshot_date"})
    table_df = (
        sub.merge(ld_all, left_on=["item", "east_macro_region", "date_key"], right_on=["item", "east_macro_region", "snapshot_date"])
        .groupby(["item", "material_group", "unit", "east_macro_region", "snapshot_date"], as_index=False)
        .agg(peninsular_rm=("peninsular_baseline_price", "mean"), east_rm=("east_price", "mean"), premium_pct=("east_premium_pct", "mean"))
        .sort_values("premium_pct", ascending=False)
        .round(2)
    )
    st.dataframe(table_df, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Regional Spread Snapshot (CSV)",
        data=table_df.to_csv(index=False).encode("utf-8"),
        file_name="east_malaysia_price_spread.csv",
        mime="text/csv",
    )


def render_page_3_vop_simulator(marts: dict[str, pd.DataFrame]) -> None:
    st.title("03 / Tender Escalation & VOP Margin Erosion Simulator")
    st.caption("Quantifying fixed-price lump-sum exposure vs. JKR Variation of Price (VOP) protection")

    vop = marts["vop"]
    col_ctrl, col_out = st.columns([1.05, 1.85], gap="large")

    with col_ctrl:
        st.subheader("Contract & What-If Parameters")
        reg = st.selectbox("Region", ["Peninsular Malaysia", "Sabah", "Sarawak", "All Malaysia"], key="p3_reg")
        sys_type = st.selectbox("Structural System", ["Reinforced Concrete", "Steel Frame", "Timber", "All Systems"], key="p3_sys")
        contract_rm = st.slider("Contract Value (RM Million)", 5, 300, 50, step=5, key="p3_val")
        base_margin = st.slider("Assumed Base Profit Margin (%)", 3.0, 20.0, 8.0, step=0.5, key="p3_mgn")
        duration_m = st.radio("Project Duration (Months)", [12, 24, 36], index=1, horizontal=True, key="p3_dur")
        mat_share = st.slider("Structural Material Share of Cost (%)", 30, 65, 45, step=5, key="p3_mat")
        vop_active = st.toggle("JKR VOP Clause Active (80% Pass-Through)", value=False, key="p3_vop")

    sub = vop.copy()
    if reg != "All Malaysia":
        sub = sub[sub["macro_region"] == reg]
    if sys_type != "All Systems":
        sub = sub[sub["structural_system"] == sys_type]

    esc_col = f"escalation_{duration_m}m_pct"
    series = sub[esc_col].dropna().to_numpy()
    p50 = float(np.percentile(series, 50)) if len(series) else 0.0
    p90 = float(np.percentile(series, 90)) if len(series) else 0.0
    max_e = float(np.max(series)) if len(series) else 0.0

    base_profit = contract_rm * (base_margin / 100.0)
    unhedged = 0.20 if vop_active else 1.00
    absorbed_p90 = contract_rm * (mat_share / 100.0) * (p90 / 100.0) * unhedged
    net_profit = base_profit - absorbed_p90
    net_margin_pct = (net_profit / contract_rm) * 100.0
    contingency_pct = (mat_share / 100.0) * (p90 / 100.0) * unhedged * 100.0

    with col_out:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(f"{duration_m}M P90 Escalation", f"{p90:+.2f}%", f"P50: {p50:+.2f}% · Max: {max_e:+.2f}%")
        k2.metric("Absorbed Cost @ P90", f"RM {absorbed_p90:.2f}M", "20% unhedged" if vop_active else "100% lump-sum")
        k3.metric("Residual Net Profit", f"RM {net_profit:.2f}M", f"{net_margin_pct:.2f}% margin")
        k4.metric("Required Contingency", f"+{contingency_pct:.2f}%", "To shield base margin")

        wf = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=["absolute", "relative", "total"],
                x=["Base Contract Profit", "Absorbed Escalation @ P90", "Residual Net Profit"],
                y=[base_profit, -absorbed_p90, net_profit],
                text=[f"RM {base_profit:.2f}M", f"-RM {absorbed_p90:.2f}M", f"RM {net_profit:.2f}M"],
                textposition="outside",
                increasing=dict(marker=dict(color=TEAL)),
                decreasing=dict(marker=dict(color=ORANGE)),
                totals=dict(marker=dict(color=NAVY if net_profit >= 0 else "#DC2626")),
            )
        )
        wf.update_layout(title=f"RM {contract_rm}M Contract Margin Waterfall @ P90 {duration_m}M Stress", yaxis_title="RM Million")
        st.plotly_chart(apply_swiss_layout(wf, height=340), use_container_width=True)

    tl = (
        sub.dropna(subset=[esc_col])
        .groupby("tender_start_date", as_index=False)[esc_col]
        .agg(p50="median", p90=lambda s: float(np.percentile(s, 90)))
        .sort_values("tender_start_date")
    )
    fig_tl = go.Figure()
    fig_tl.add_trace(go.Scatter(x=tl["tender_start_date"], y=tl["p90"], name="P90 Severe Escalation", line=dict(color=ORANGE, width=1.8, dash="dash")))
    fig_tl.add_trace(go.Scatter(x=tl["tender_start_date"], y=tl["p50"], name="Median (P50) Escalation", line=dict(color=NAVY, width=2.4)))
    fig_tl.add_hline(y=0.0, line_color=INK, line_width=1.0)
    fig_tl.update_layout(title=f"Historical {duration_m}-Month Forward Escalation by Tender Start Date", yaxis_title="Forward Escalation (%)")
    st.plotly_chart(apply_swiss_layout(fig_tl, height=350), use_container_width=True)


def render_page_4_statistical_lab(reports: dict[str, dict]) -> None:
    st.title("04 / Statistical Lab, K-Means Personas & Causal Shocks")
    st.caption("Benjamini-Hochberg FDR hypothesis testing, unsupervised K-Means material risk clustering, and zero-lookahead shock detection")

    hyp = reports["hyp"]
    km = reports["kmeans"]
    shocks = reports["shocks"]

    st.subheader(f"Benjamini-Hochberg FDR Hypothesis Ledger ({hyp['significant_count']}/{hyp['total_tests']} Significant)")
    hyp_df = pd.DataFrame(hyp["tests"])[["test_id", "hypothesis", "method", "sample_n", "effect_size", "ci_95", "q_value_bh_fdr", "verdict"]]
    st.dataframe(hyp_df, use_container_width=True, hide_index=True)

    st.subheader(f"Unsupervised K-Means Civil Material Risk Personas (k={km['selected_k']}, n={km['total_materials_clustered']})")
    mdf = pd.DataFrame(km["materials"])
    fig_km = px.scatter(
        mdf,
        x="mom_vol_pct",
        y="cum_inf_pct",
        color="cluster_name",
        hover_name="item",
        hover_data=["material_group", "max_drawdown_pct", "post23_drift_pct"],
        color_discrete_sequence=[ORANGE, NAVY, TEAL, PURPLE],
        title="Cumulative Price Inflation (2019–2026) vs. Monthly Volatility (%)",
        labels={"mom_vol_pct": "Monthly Volatility (Std Dev MoM %)", "cum_inf_pct": "Cumulative Growth 2019–2026 (%)"},
    )
    st.plotly_chart(apply_swiss_layout(fig_km, height=430), use_container_width=True)

    st.subheader(f"Strictly Causal Trailing-24M Supply Shocks ({shocks['total_shocks_flagged']} Flagged)")
    sh_df = pd.DataFrame(shocks["all_shocks"])
    c1, c2 = st.columns(2)
    with c1:
        dom = st.selectbox("Domain", ["All", "Building BCI", "Civil Material Price"], key="p4_dom")
    with c2:
        reg = st.selectbox("Macro Region", ["All"] + sorted(sh_df["macro_region"].unique().tolist()), key="p4_reg")
    if dom != "All":
        sh_df = sh_df[sh_df["domain"] == dom]
    if reg != "All":
        sh_df = sh_df[sh_df["macro_region"] == reg]
    st.dataframe(sh_df.head(30), use_container_width=True, hide_index=True)


def render_page_5_forecast_and_recon(reports: dict[str, dict]) -> None:
    st.title("05 / 4-Fold Rolling-Origin BCI Forecast & Reconciliation Audit")
    st.caption("6-model expanding-window CV (Nov 2024 – Oct 2026), 2,000-path bootstrap intervals, and 20-KPI cross-engine verification")

    fc = reports["forecast"]
    recon = reports["recon"]

    sel_series = st.radio(
        "Target BCI Series",
        ["peninsular_rc", "east_my_rc"],
        format_func=lambda k: fc["series"][k]["series_label"],
        horizontal=True,
        key="p5_series",
    )
    s_data = fc["series"][sel_series]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("4-Fold CV Winner", s_data["winning_model"], f"MASE: {s_data['winner_cv_mase']}")
    k2.metric("4-Fold CV MAPE", f"{s_data['winner_cv_mape_pct']}%", f"Latest Holdout: {s_data['winner_latest_holdout_mape_pct']}%")
    k3.metric("Apr 2027 Point Target", f"{s_data['end_of_horizon_point']:.2f}", s_data["forecast_horizon"])
    k4.metric("95% Bootstrap PI", f"{s_data['end_of_horizon_95_pi'][0]}–{s_data['end_of_horizon_95_pi'][1]}", "2,000 simulated paths")

    pts = pd.DataFrame(s_data["series_points"])
    act = pts[pts["actual"].notna()]
    fut = pts[pts["record_type"] == "forecast"]

    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=act["date_key"], y=act["actual"], name="Actual BCI", line=dict(color=NAVY, width=2.5)))
    fig_fc.add_trace(go.Scatter(x=fut["date_key"], y=fut["upper_95"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig_fc.add_trace(go.Scatter(x=fut["date_key"], y=fut["lower_95"], fill="tonexty", fillcolor="rgba(31,78,120,0.16)", line=dict(width=0), name="95% Bootstrap PI"))
    fig_fc.add_trace(go.Scatter(x=fut["date_key"], y=fut["upper_80"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig_fc.add_trace(go.Scatter(x=fut["date_key"], y=fut["lower_80"], fill="tonexty", fillcolor="rgba(31,78,120,0.28)", line=dict(width=0), name="80% Bootstrap PI"))
    fig_fc.add_trace(go.Scatter(x=fut["date_key"], y=fut["forecast"], name=f"6M Forecast ({s_data['winning_model']})", line=dict(color=ORANGE, width=2.4, dash="dash")))
    fig_fc.update_layout(title=f"{s_data['series_label']} — 6-Month Forecast & Bootstrap Intervals", yaxis_title="BCI Index (Jan 2023 = 100)")
    st.plotly_chart(apply_swiss_layout(fig_fc, height=420), use_container_width=True)

    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("6-Model 4-Fold CV Benchmark")
        st.dataframe(pd.DataFrame(s_data["model_benchmark"]), use_container_width=True, hide_index=True)
    with c_right:
        st.subheader(f"Cross-Engine KPI Reconciliation ({recon['passed_kpis']}/{recon['total_kpis']} {recon['overall_status']})")
        st.dataframe(pd.DataFrame(recon["kpis"]), use_container_width=True, hide_index=True)


def render_page_6_powerbi_assembly(pbi: dict[str, str]) -> None:
    st.title("06 / Power BI Desktop Assembly Pipeline & DAX Hub")
    st.caption("Complete Star Schema relationship specification, Swiss theme JSON, and 30+ DAX measures ready for Power BI Desktop")

    steps = [
        ("Stage 01 · Import Exported Mart CSVs", "Connect Power BI Desktop (Get Data -> Text/CSV) to the 8 core tables in data/marts/: 4 dimensions (dim_date, dim_region, dim_building_category, dim_material) + 4 analytical marts."),
        ("Stage 02 · Configure 12 Star Schema Relations", "Mark dim_date as Date Table (date_key), then establish 12 One-to-Many (1:*) single-direction relationships from dimensions into each mart table."),
        ("Stage 03 · Apply Swiss-Editorial Theme JSON", "In View -> Themes -> Browse for themes, load powerbi/theme/malaysia_civil_theme.json (#111827 Ink, #F5F3EE Canvas, #64748B Slate, #FFFFFF Surface)."),
        ("Stage 04 · Load 30+ DAX Measures & What-If Params", "Create _Measures table, paste malaysia_civil_dax_measures.txt, and add 4 Numeric Parameters (Contract Value, Margin %, Duration, VOP Clause Toggle) for the VOP Simulator."),
    ]
    for title, desc in steps:
        st.markdown(f"**{title}** — {desc}")

    d1, d2, d3 = st.columns(3)
    d1.download_button("Download DAX Catalog (.txt)", pbi["dax"], file_name="malaysia_civil_dax_measures.txt", mime="text/plain")
    d2.download_button("Download Power BI Theme (.json)", pbi["theme"], file_name="malaysia_civil_theme.json", mime="application/json")
    d3.download_button("Download Assembly Blueprint (.md)", pbi["blueprint"], file_name="powerbi_blueprint.md", mime="text/markdown")

    st.subheader("DAX Measure Catalog Preview")
    st.code(pbi["dax"], language="dax")


def main() -> None:
    marts = load_marts()
    reports = load_reports()
    pbi = load_powerbi_artifacts()

    with st.sidebar:
        st.markdown("### 🏗️ Malaysia Civil Cost BI")
        st.caption("OpenDOSM / JKR / CIDB · 2008–2026")
        page = st.radio(
            "Navigation",
            [
                "01 / Executive Cost Pulse",
                "02 / East MY Price Disparity",
                "03 / Tender & VOP Simulator",
                "04 / Statistical Lab & K-Means",
                "05 / 4-Fold Forecast & Recon",
                "06 / Power BI Assembly & DAX",
            ],
            key="nav_page",
        )
        st.divider()
        st.caption("127,653 Official Records · 20/20 KPIs Reconciled (0.000000 var)")

    if page == "01 / Executive Cost Pulse":
        render_page_1_executive_pulse(marts, reports)
    elif page == "02 / East MY Price Disparity":
        render_page_2_regional_disparity(marts)
    elif page == "03 / Tender & VOP Simulator":
        render_page_3_vop_simulator(marts)
    elif page == "04 / Statistical Lab & K-Means":
        render_page_4_statistical_lab(reports)
    elif page == "05 / 4-Fold Forecast & Recon":
        render_page_5_forecast_and_recon(reports)
    else:
        render_page_6_powerbi_assembly(pbi)


if __name__ == "__main__":
    main()
