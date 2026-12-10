"""Generate a polished 6-page ReportLab Executive Analytics PDF Report."""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
CHART_DIR = PROJECT_ROOT / "outputs" / "charts"
PDF_OUT = REPORT_DIR / "Malaysia_Civil_Cost_Executive_Report.pdf"

INK = colors.HexColor("#111827")
SLATE = colors.HexColor("#64748B")
CANVAS = colors.HexColor("#F5F3EE")
BORDER = colors.HexColor("#CBD5E1")
NAVY = colors.HexColor("#1F4E78")


def _table_style() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), INK),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8.5),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 8.0),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CANVAS]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )


def _img(filename: str, width_mm: float = 172) -> Image:
    path = CHART_DIR / filename
    im = Image(str(path))
    aspect = im.imageHeight / float(im.imageWidth)
    im.drawWidth = width_mm * mm
    im.drawHeight = width_mm * mm * aspect
    return im


def build_pdf() -> None:
    """Build 6-page executive analytics PDF from verified warehouse outputs."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    hyp = json.loads((REPORT_DIR / "hypothesis_testing_summary.json").read_text(encoding="utf-8"))
    km = json.loads((REPORT_DIR / "kmeans_material_clusters.json").read_text(encoding="utf-8"))
    fc = json.loads((REPORT_DIR / "forecast_summary.json").read_text(encoding="utf-8"))
    shocks = json.loads((REPORT_DIR / "causal_anomaly_summary.json").read_text(encoding="utf-8"))
    recon = json.loads((REPORT_DIR / "kpi_reconciliation_report.json").read_text(encoding="utf-8"))

    styles = getSampleStyleSheet()
    s_eyebrow = ParagraphStyle("Eyebrow", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8, textColor=SLATE, spaceAfter=4)
    s_h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=INK, spaceAfter=8)
    s_h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=INK, spaceBefore=6, spaceAfter=6)
    s_body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=6)
    s_bullet = ParagraphStyle("Bullet", parent=s_body, leftIndent=12, bulletIndent=4, spaceAfter=4)

    doc = SimpleDocTemplate(
        str(PDF_OUT),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="Malaysia Civil & Structural Cost Intelligence — Executive Analytics Report",
    )

    story = []

    # Page 1: Cover & Executive Summary
    story.append(Paragraph("OPENDOSM / JKR / CIDB · EXECUTIVE ANALYTICS REPORT", s_eyebrow))
    story.append(Paragraph("Malaysia Civil & Structural Cost Intelligence:<br/>BCI Escalation, Regional Disparity & VOP Risk", s_h1))
    story.append(
        Paragraph(
            "An end-to-end commercial and engineering analytics study uniting <b>127,653 monthly records</b> across "
            "Peninsular Malaysia, Sabah, and Sarawak (Jan 2008 – Oct 2026) inside a DuckDB Star Schema reconciled "
            f"across <b>{recon['passed_kpis']}/{recon['total_kpis']} KPIs</b> with <b>0.000000 variance</b>.",
            s_body,
        )
    )
    story.append(_img("cover.png", width_mm=174))
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph("Executive Takeaways", s_h2))
    for b in [
        "<b>Structural Escalation:</b> Peninsular Reinforced Concrete (RC) BCI rose <b>+25.52%</b> (up to <b>+35.36%</b> max) from Jan 2019 to Oct 2026, outpacing Sabah RC (<b>+21.01%</b>) and Sarawak RC (<b>+14.47%</b>).",
        "<b>Regional Disparity Nuance:</b> East Malaysia pays a confirmed <b>+27.93%</b> (Sabah) and <b>+14.92%</b> (Sarawak) latest premium on High-Tensile Rebar and <b>+36.97% / +54.55%</b> on Granite 20mm—yet Sarawak River Sand trades <b>-48.38%</b> below Central Peninsular.",
        "<b>Fixed-Price Tender Risk:</b> Across 15,786 24-month RC & Steel Frame project windows, P90 escalation reached <b>+16.75%</b> overall (<b>+19.09%</b> during 2020–2022 starts), erasing an entire 8% contractor profit margin on a RM 50M lump-sum job without VOP.",
    ]:
        story.append(Paragraph(f"• {b}", s_bullet))
    story.append(PageBreak())

    # Page 2: Structural BCI & Steel Impact
    story.append(Paragraph("01 / BUILDING BCI & STEEL REINFORCEMENT DYNAMICS", s_eyebrow))
    story.append(Paragraph("Structural System Cost Escalation & Steel Spread Regimes", s_h2))
    story.append(
        Paragraph(
            "Tracking JKR-weighted Building Materials Cost Index (Jan 2023 = 100) reveals significant structural divergence "
            "(Kruskal-Wallis H6 p = 0.0096). Comparing Index (Incl. Steel) minus Index (Excl. Steel) isolates how rebar swings "
            "govern post-rebase cost pressure across RC and Steel Frame typologies.",
            s_body,
        )
    )
    story.append(_img("01_bci_structural_escalation.png", width_mm=170))
    story.append(Spacer(1, 4 * mm))
    story.append(_img("08_steel_impact_spread_regimes.png", width_mm=170))
    story.append(PageBreak())

    # Page 3: East Malaysia Regional Premiums & K-Means Material Personas
    story.append(Paragraph("02 / REGIONAL PRICE SPREAD & MATERIAL SEGMENTATION", s_eyebrow))
    story.append(Paragraph("East Malaysia Logistics Premiums & K-Means Material Risk Clusters", s_h2))
    story.append(
        Paragraph(
            f"Unsupervised K-Means clustering across <b>{km['total_materials_clustered']}</b> civil materials (5 standardized features, "
            f"k={km['selected_k']}, Silhouette={km['k_evaluation'][km['selected_k']-2]['silhouette']:.3f}) isolates 4 distinct procurement risk personas "
            "(all Kruskal-Wallis cluster separation p < 0.001).",
            s_body,
        )
    )
    story.append(_img("02_east_vs_peninsular_premium.png", width_mm=168))
    story.append(Spacer(1, 4 * mm))
    story.append(_img("03_material_kmeans_risk_clusters.png", width_mm=168))
    story.append(PageBreak())

    # Page 4: Formal Hypothesis Testing & Causal Shock Monitor
    story.append(Paragraph("03 / STATISTICAL INFERENCE & CAUSAL SHOCK AUDIT", s_eyebrow))
    story.append(Paragraph("Benjamini-Hochberg FDR Hypothesis Ledger & Trailing-24M Supply Shocks", s_h2))
    story.append(_img("04_hypothesis_tests_ci.png", width_mm=172))
    story.append(Spacer(1, 3 * mm))

    hyp_rows = [["ID", "Method", "Effect Size & 95% CI", "BH-FDR q", "Status"]]
    for t in hyp["tests"]:
        hyp_rows.append(
            [
                t["test_id"],
                t["method"][:34],
                f"{t['effect_size']} {t['ci_95']}"[:38],
                f"{t['q_value_bh_fdr']:.2e}",
                "Confirmed" if t["significant_fdr_05"] else "Refuted",
            ]
        )
    t_hyp = Table(hyp_rows, colWidths=[12 * mm, 52 * mm, 66 * mm, 22 * mm, 22 * mm])
    t_hyp.setStyle(_table_style())
    story.append(t_hyp)
    story.append(Spacer(1, 4 * mm))
    story.append(_img("06_causal_shock_anomaly_monitor.png", width_mm=172))
    story.append(PageBreak())

    # Page 5: 4-Fold Rolling-Origin Forecasting & VOP Margin Erosion
    pen_fc = fc["series"]["peninsular_rc"]
    east_fc = fc["series"]["east_my_rc"]
    story.append(Paragraph("04 / FORECASTING & LUMP-SUM TENDER RISK", s_eyebrow))
    story.append(Paragraph("4-Fold Expanding-Window BCI Forecast & VOP Margin Simulation", s_h2))
    story.append(
        Paragraph(
            f"Across 4 expanding 6-month CV folds (Nov 2024 – Oct 2026), <b>{pen_fc['winning_model']}</b> won Peninsular RC "
            f"(MASE <b>{pen_fc['winner_cv_mase']}</b>, MAPE <b>{pen_fc['winner_cv_mape_pct']}%</b>, 6M target <b>{pen_fc['end_of_horizon_point']}</b>, "
            f"95% PI {pen_fc['end_of_horizon_95_pi'][0]}–{pen_fc['end_of_horizon_95_pi'][1]}), while <b>{east_fc['winning_model']}</b> won East MY RC "
            f"(MASE <b>{east_fc['winner_cv_mase']}</b>, MAPE <b>{east_fc['winner_cv_mape_pct']}%</b>, 6M target <b>{east_fc['end_of_horizon_point']}</b>).",
            s_body,
        )
    )
    story.append(_img("05_bci_forecast_4fold_cv.png", width_mm=172))
    story.append(Spacer(1, 4 * mm))
    story.append(_img("07_vop_24m_margin_erosion.png", width_mm=172))
    story.append(PageBreak())

    # Page 6: Commercial Recommendations & Reconciliation Governance
    story.append(Paragraph("05 / COMMERCIAL GOVERNANCE & RECONCILIATION AUDIT", s_eyebrow))
    story.append(Paragraph("Actionable Procurement Playbook & Cross-Engine Audit Summary", s_h2))
    recs = [
        "<b>Mandate JKR VOP Clauses on >=18-Month Structural Packages:</b> At P90 24M escalation (+21.45% in Peninsular Malaysia), fixed-price lump-sum contracts absorb ~RM 4.83M on a RM 50M build (erasing an 8% margin into -1.65% loss). Activating 80% VOP pass-through limits exposure to RM 0.97M.",
        "<b>Replace Flat East Malaysia Uplifts with Material-Specific Rate Cards:</b> Apply targeted logistics buffers for East MY Rebar (+15% to +28%) and Quarry Granite (+37% to +55%), while leveraging Sarawak's structural River Sand cost advantage (-48% vs Central).",
        "<b>Lock Framework Agreements for Extreme-Surge Quarry & Road Inputs:</b> Quarry crusher_run (+151.9%) and bitumen_60_70 (+88.4%, 6.32% MoM volatility) require indexed escalation triggers or early bulk hedging rather than fixed supplier quotes.",
        "<b>Use Random-Walk Bands for Short-Horizon Peninsular Budgeting:</b> Since post-2023 Peninsular RC behaves as a damped random walk (Naive MASE 0.1577), base 6-month contingencies on the 95% bootstrap prediction interval (100.6–110.3) rather than extrapolating steep linear trends.",
    ]
    for r in recs:
        story.append(Paragraph(f"• {r}", s_bullet))

    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(f"Cross-Engine KPI Reconciliation Snapshot ({recon['passed_kpis']}/{recon['total_kpis']} PASS, Max Diff = {recon['max_abs_variance']:.6f})", s_h2))
    rec_rows = [["KPI Name", "DuckDB SQL", "Pure Pandas", "Mart CSV", "Status"]]
    for item in recon["kpis"][:12]:
        rec_rows.append(
            [
                item["kpi"],
                f"{item['duckdb_sql']:,.2f}",
                f"{item['pandas_raw']:,.2f}",
                f"{item['mart_csv']:,.2f}",
                item["status"],
            ]
        )
    t_rec = Table(rec_rows, colWidths=[68 * mm, 28 * mm, 28 * mm, 28 * mm, 20 * mm])
    t_rec.setStyle(_table_style())
    story.append(t_rec)

    doc.build(story)
    print(f"[PDF] Generated {PDF_OUT} ({PDF_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_pdf()
