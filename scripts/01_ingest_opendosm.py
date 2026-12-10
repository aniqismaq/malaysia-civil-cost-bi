"""Download and validate OpenDOSM Building Materials Cost Index & Civil Prices CSVs."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

DATASETS = [
    {
        "name": "bci_building_peninsular",
        "url": "https://storage.dosm.gov.my/bci/bci_building_peninsular.csv",
        "expected_columns": ["date", "building", "region", "index_excl_steel", "index_incl_steel"],
    },
    {
        "name": "bci_building_sabah_sarawak",
        "url": "https://storage.dosm.gov.my/bci/bci_building_sabah_sarawak.csv",
        "expected_columns": ["date", "building", "region", "index_excl_steel", "index_incl_steel"],
    },
    {
        "name": "bci_civil_peninsular",
        "url": "https://storage.dosm.gov.my/bci/bci_civil_peninsular.csv",
        "expected_columns": ["date", "item", "unit", "region", "price"],
    },
    {
        "name": "bci_civil_sabah_sarawak",
        "url": "https://storage.dosm.gov.my/bci/bci_civil_sabah_sarawak.csv",
        "expected_columns": ["date", "item", "unit", "region", "price"],
    },
]

HEADERS = {
    "User-Agent": "Malaysia-Civil-Cost-BI/1.0 (OpenDOSM portfolio pipeline)"
}


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest for a file."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ingest_all() -> None:
    """Download all configured OpenDOSM CSVs, validate schemas, and write manifest.json."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {
        "ingested_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "Department of Statistics Malaysia (OpenDOSM / JKR / CIDB)",
        "license": "CC-BY-4.0",
        "datasets": [],
    }
    total_rows = 0

    for spec in DATASETS:
        name = spec["name"]
        url = spec["url"]
        dest = RAW_DIR / f"{name}.csv"

        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        dest.write_bytes(resp.content)

        df = pd.read_csv(dest)
        actual_cols = list(df.columns)
        if actual_cols != spec["expected_columns"]:
            raise ValueError(
                f"Schema mismatch for {name}: expected {spec['expected_columns']}, got {actual_cols}"
            )
        if df.empty:
            raise ValueError(f"Dataset {name} is empty.")

        parsed_dates = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="raise")
        min_date = parsed_dates.min().strftime("%Y-%m-%d")
        max_date = parsed_dates.max().strftime("%Y-%m-%d")
        row_count = int(len(df))
        total_rows += row_count

        entry = {
            "name": name,
            "url": url,
            "file": str(dest.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "row_count": row_count,
            "columns": actual_cols,
            "min_date": min_date,
            "max_date": max_date,
            "sha256": sha256_file(dest),
        }
        manifest["datasets"].append(entry)
        print(f"[OK] {name}: {row_count:,} rows ({min_date} to {max_date})")

    manifest["total_rows"] = total_rows
    manifest_path = RAW_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[DONE] Total rows ingested: {total_rows:,}. Manifest written to {manifest_path}")


if __name__ == "__main__":
    ingest_all()
