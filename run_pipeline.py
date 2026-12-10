"""Single reproducible entrypoint for Malaysia Civil & Structural Cost Intelligence."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"


def _run_script(filename: str, fn_name: str) -> None:
    path = SCRIPTS_DIR / filename
    spec = importlib.util.spec_from_file_location(filename.replace(".py", ""), path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print(f"\n=== Running {filename}::{fn_name}() ===")
    getattr(mod, fn_name)()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full Malaysia Civil Cost Intelligence pipeline.")
    parser.add_argument(
        "--skip-ingest",
        action="store_true",
        help="Skip downloading OpenDOSM CSVs and reuse existing data/raw/*.csv files.",
    )
    args = parser.parse_args()

    if not args.skip_ingest:
        _run_script("01_ingest_opendosm.py", "ingest_all")
    _run_script("02_build_warehouse.py", "build_warehouse")
    _run_script("03_statistical_analytics.py", "main")
    _run_script("04_visualizations_and_cover.py", "main")
    _run_script("05_export_web_cube.py", "export_web_cube")
    _run_script("06_generate_executive_pdf.py", "build_pdf")
    _run_script("07_generate_powerbi_pipeline_diagram.py", "build_diagram")
    print("\n[SUCCESS] Full Malaysia Civil & Structural Cost Intelligence pipeline complete.")


if __name__ == "__main__":
    main()
