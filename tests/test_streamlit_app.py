"""Automated Streamlit AppTest smoke verification across all 6 BI pages."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"

PAGES = [
    "01 / Executive Cost Pulse",
    "02 / East MY Price Disparity",
    "03 / Tender & VOP Simulator",
    "04 / Statistical Lab & K-Means",
    "05 / 4-Fold Forecast & Recon",
    "06 / Power BI Assembly & DAX",
]


def test_streamlit_all_6_pages_render_without_exception():
    for page_label in PAGES:
        at = AppTest.from_file(str(APP_PATH), default_timeout=25)
        at.run()
        assert not at.exception, f"Initial load failed before switching to {page_label}: {at.exception}"

        at.sidebar.radio("nav_page").set_value(page_label)
        at.run()
        assert not at.exception, f"Exception on Streamlit page '{page_label}': {at.exception}"
        assert len(at.title) >= 1
