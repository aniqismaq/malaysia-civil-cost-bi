# Cross-Engine KPI Reconciliation Report (DuckDB SQL vs Pure Pandas vs Power BI Mart CSVs)

**Status:** `PASS` (20 / 20 KPIs reconciled)  
**Max Absolute Variance:** `0.000000`  
**Audited At (UTC):** `2026-12-10T07:54:40.968309+00:00`

| KPI | DuckDB SQL | Pure Pandas (Raw) | Exported Mart CSV | Max Abs Diff | Status |
| :--- | ---: | ---: | ---: | ---: | :---: |
| `fact_bci_building_row_count` | 22,902.0000 | 22,902.0000 | 22,902.0000 | 0.000000 | PASS |
| `fact_civil_prices_row_count` | 104,751.0000 | 104,751.0000 | 104,751.0000 | 0.000000 | PASS |
| `dim_date_row_count` | 226.0000 | 226.0000 | 226.0000 | 0.000000 | PASS |
| `dim_region_row_count` | 18.0000 | 18.0000 | 18.0000 | 0.000000 | PASS |
| `dim_building_category_row_count` | 10.0000 | 10.0000 | 10.0000 | 0.000000 | PASS |
| `dim_material_row_count` | 78.0000 | 78.0000 | 78.0000 | 0.000000 | PASS |
| `latest_bci_peninsular_rc_avg_incl_steel` | 105.7278 | 105.7278 | 105.7278 | 0.000000 | PASS |
| `latest_bci_sabah_rc_avg_incl_steel` | 102.0333 | 102.0333 | 102.0333 | 0.000000 | PASS |
| `latest_bci_sarawak_rc_avg_incl_steel` | 99.8889 | 99.8889 | 99.8889 | 0.000000 | PASS |
| `latest_bci_steel_impact_spread_avg` | -4.7057 | -4.7057 | -4.7057 | 0.000000 | PASS |
| `latest_peninsular_central_rebar_ht_16_25_rm` | 2,645.9000 | 2,645.9000 | 2,645.9000 | 0.000000 | PASS |
| `latest_sabah_rebar_ht_16_25_avg_rm` | 3,384.9333 | 3,384.9333 | 3,384.9333 | 0.000000 | PASS |
| `latest_sarawak_rebar_ht_16_25_avg_rm` | 3,040.7297 | 3,040.7297 | 3,040.7297 | 0.000000 | PASS |
| `latest_peninsular_central_cement_rm` | 25.1500 | 25.1500 | 25.1500 | 0.000000 | PASS |
| `latest_peninsular_central_granite_20mm_rm` | 55.0000 | 55.0000 | 55.0000 | 0.000000 | PASS |
| `latest_sabah_granite_20mm_avg_rm` | 75.3333 | 75.3333 | 75.3333 | 0.000000 | PASS |
| `latest_sarawak_sand_river_avg_rm` | 42.8067 | 42.8067 | 42.8067 | 0.000000 | PASS |
| `latest_peninsular_bitumen_60_70_rm` | 3,900.0000 | 3,900.0000 | 3,900.0000 | 0.000000 | PASS |
| `vop_24m_rc_steel_p50_pct` | 2.7710 | 2.7710 | 2.7710 | 0.000000 | PASS |
| `vop_24m_rc_steel_p90_pct` | 16.7490 | 16.7490 | 16.7490 | 0.000000 | PASS |