"""Generate Swiss-editorial architecture diagram for the Power BI Desktop Assembly Pipeline."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHART_OUT = PROJECT_ROOT / "outputs" / "charts" / "09_powerbi_assembly_pipeline.png"

INK = "#111827"
SLATE = "#64748B"
CANVAS = "#F5F3EE"
SURFACE = "#FFFFFF"
NAVY = "#1F4E78"
ORANGE = "#C2410C"
TEAL = "#0F766E"


def build_diagram() -> None:
    """Render 5-stage Power BI Desktop Assembly Pipeline diagram (1600x820)."""
    CHART_OUT.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(16, 8.2), facecolor=CANVAS)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Header band
    ax.add_patch(patches.Rectangle((2, 81), 96, 15, facecolor=INK, edgecolor="none"))
    ax.text(4, 91.5, "POWER BI DESKTOP SEMANTIC MODEL & ASSEMBLY PIPELINE", fontsize=10.5, fontweight="bold", color="#CBD5E1")
    ax.text(4, 86.2, "From OpenDOSM Raw CSVs to a 12-Relation Star Schema & What-If VOP Margin Simulator", fontsize=16.2, fontweight="bold", color=SURFACE)
    ax.text(4, 82.5, "Reproducible 5-Stage Assembly Architecture  |  10 Governed Marts  |  30+ DAX Measures  |  Swiss-Editorial Theme JSON", fontsize=10.5, color="#E2E8F0")

    stages = [
        (
            "STAGE 01",
            "OpenDOSM Raw Feeds",
            NAVY,
            [
                "• 4 official CSV feeds (CC-BY-4.0)",
                "• bci_building_peninsular",
                "• bci_building_sabah_sarawak",
                "• bci_civil_peninsular",
                "• bci_civil_sabah_sarawak",
                "• 127,653 rows (2008–2026)",
                "• SHA-256 manifest verified",
            ],
        ),
        (
            "STAGE 02",
            "DuckDB Star Schema",
            TEAL,
            [
                "• 4 Conformed Dimensions:",
                "  dim_date, dim_region,",
                "  dim_building_category,",
                "  dim_material",
                "• 2 Fact Tables + 4 Marts",
                "• 8/8 SQL DQ Assertions PASS",
                "• 20/20 KPI Recon (0.000000)",
            ],
        ),
        (
            "STAGE 03",
            "Power BI CSV Export",
            SLATE,
            [
                "• data/marts/*.csv (10 tables)",
                "• dim_* (226 / 18 / 10 / 78)",
                "• mart_bci_trends (22,902)",
                "• mart_material_price (104,751)",
                "• mart_regional_spread (62,170)",
                "• mart_vop_scenarios (22,446)",
                "• Clean types + Date Table key",
            ],
        ),
        (
            "STAGE 04",
            "Semantic Model & DAX",
            ORANGE,
            [
                "• 12x 1:* Single-Dir Relations",
                "• Mark dim_date as Date Table",
                "• Load malaysia_civil_theme.json",
                "• Paste 30+ DAX measures into",
                "  centralized _Measures table",
                "• Add 4 What-If Parameters:",
                "  Value, Margin, Duration, VOP",
            ],
        ),
        (
            "STAGE 05",
            "3-Page Executive BI",
            INK,
            [
                "• Page 1: Executive Cost Pulse",
                "  (BCI trends & steel spread)",
                "• Page 2: East MY Disparity",
                "  (Sabah/Sarawak vs Central)",
                "• Page 3: VOP Tender Simulator",
                "  (Live P90 margin waterfall)",
                "• Paired w/ 6-page Streamlit app",
            ],
        ),
    ]

    x_positions = [2.5, 22.0, 41.5, 61.0, 80.5]
    box_w = 17.0
    box_y = 24.0
    box_h = 50.0

    for idx, (x, (stage_tag, title, accent, bullets)) in enumerate(zip(x_positions, stages)):
        ax.add_patch(patches.Rectangle((x, box_y), box_w, box_h, facecolor=SURFACE, edgecolor="#CBD5E1", linewidth=1.3))
        ax.add_patch(patches.Rectangle((x, box_y + box_h - 1.6), box_w, 1.6, facecolor=accent, edgecolor="none"))
        ax.text(x + 1.0, box_y + box_h - 5.2, stage_tag, fontsize=9, fontweight="bold", color=SLATE)
        ax.text(x + 1.0, box_y + box_h - 9.2, title, fontsize=11.5, fontweight="bold", color=INK)
        ax.plot([x + 1.0, x + box_w - 1.0], [box_y + box_h - 11.4, box_y + box_h - 11.4], color="#E2E8F0", linewidth=1.0)

        y_cur = box_y + box_h - 15.5
        for line in bullets:
            ax.text(x + 1.0, y_cur, line, fontsize=8.8, color=INK)
            y_cur -= 4.6

        if idx < len(stages) - 1:
            ax.annotate(
                "",
                xy=(x_positions[idx + 1] - 0.3, box_y + box_h / 2),
                xytext=(x + box_w + 0.3, box_y + box_h / 2),
                arrowprops=dict(arrowstyle="-|>,head_width=0.5,head_length=0.6", color=INK, lw=1.8),
            )

    # Bottom governance summary bar
    ax.add_patch(patches.Rectangle((2.5, 7.5), 95.0, 11.5, facecolor=SURFACE, edgecolor="#CBD5E1", linewidth=1.1))
    ax.text(4.0, 15.2, "PORTFOLIO DELIVERY ARCHITECTURE: DUAL INTERACTIVE SURFACE + DOWNLOADABLE POWER BI ARTIFACTS", fontsize=9.5, fontweight="bold", color=SLATE)
    ax.text(
        4.0,
        10.5,
        "1) Built-in Zero-Wait Browser Explorer (5 tabs)   ·   2) 6-Page Streamlit BI App (app.py, 6/6 AppTest PASS)   ·   3) Power BI Desktop Kit (DAX + Theme + Blueprint)",
        fontsize=9.3,
        fontweight="bold",
        color=INK,
    )

    ax.text(2.5, 2.5, "Source: OpenDOSM (JKR / CIDB, CC-BY-4.0)  |  Artifact: powerbi/measures/malaysia_civil_dax_measures.txt & docs/powerbi_blueprint.md", fontsize=8.8, color=SLATE)
    fig.tight_layout()
    fig.savefig(CHART_OUT, dpi=160, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print(f"[OK] Saved Power BI pipeline diagram: {CHART_OUT} ({CHART_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_diagram()
