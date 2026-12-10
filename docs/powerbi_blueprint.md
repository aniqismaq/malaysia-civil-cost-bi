# Power BI Desktop Blueprint — Malaysia Structural Cost Escalation & VOP Risk Monitor

This blueprint provides a step-by-step guide to connect Power BI Desktop to the exported CSV marts in `data/marts/`, configure the Star Schema relationships, implement production-ready DAX measures (including the **Tender & VOP What-If Simulator**), and lay out the 3-page executive dashboard.

---

## 1. Import Data into Power BI Desktop

1. Open **Power BI Desktop** -> **Get data** -> **Text/CSV** (or **Folder** -> filter `.csv` from `data/marts/`).
2. Import the following tables:
   - **Dimensions:** `dim_date.csv`, `dim_region.csv`, `dim_building_category.csv`, `dim_material.csv`
   - **Facts / Marts:** `mart_bci_trends.csv`, `mart_material_price_analytics.csv`, `mart_regional_spread.csv`, `mart_vop_escalation_scenarios.csv`
3. In **Power Query**, verify data types:
   - `date_key` / `tender_start_date` -> **Date**
   - `year`, `quarter`, `month`, `is_east_malaysia`, `is_piling`, `is_structural_core` -> **Whole Number**
   - Indices, prices, and percentage metrics -> **Decimal Number**
4. Mark `dim_date` as a **Date Table** (`Table tools -> Mark as date table -> date_key`).

---

## 2. Star Schema Relationships

Configure the following `One-to-Many (1:*)`, single-direction filter relationships in **Model View**:

| From (Dimension `1`) | Column | To (Fact / Mart `*`) | Column | Cardinality | Cross-Filter |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dim_date` | `date_key` | `mart_bci_trends` | `date_key` | `1:*` | Single |
| `dim_region` | `region_name` | `mart_bci_trends` | `region_name` | `1:*` | Single |
| `dim_building_category` | `building` | `mart_bci_trends` | `building` | `1:*` | Single |
| `dim_date` | `date_key` | `mart_material_price_analytics` | `date_key` | `1:*` | Single |
| `dim_region` | `region_name` | `mart_material_price_analytics` | `region_name` | `1:*` | Single |
| `dim_material` | `item` | `mart_material_price_analytics` | `item` | `1:*` | Single |
| `dim_date` | `date_key` | `mart_regional_spread` | `date_key` | `1:*` | Single |
| `dim_material` | `item` | `mart_regional_spread` | `item` | `1:*` | Single |
| `dim_region` | `region_name` | `mart_regional_spread` | `east_region_name` | `1:*` | Single |
| `dim_date` | `date_key` | `mart_vop_escalation_scenarios` | `tender_start_date` | `1:*` | Single |
| `dim_region` | `region_name` | `mart_vop_escalation_scenarios` | `region_name` | `1:*` | Single |
| `dim_building_category` | `building` | `mart_vop_escalation_scenarios` | `building` | `1:*` | Single |

---

## 3. Ready-to-Paste DAX Measures

Create a dedicated `_Measures` table (`Home -> Enter data -> _Measures`) and add these measures:

### Core BCI & Material Cost Measures

```dax
Latest BCI Date =
MAX ( mart_bci_trends[date_key] )

Latest BCI (Incl. Steel) =
VAR _MaxDate = [Latest BCI Date]
RETURN
CALCULATE (
    AVERAGE ( mart_bci_trends[index_incl_steel] ),
    mart_bci_trends[date_key] = _MaxDate
)

Latest BCI YoY % =
VAR _MaxDate = [Latest BCI Date]
RETURN
CALCULATE (
    AVERAGE ( mart_bci_trends[yoy_pct_incl_steel] ),
    mart_bci_trends[date_key] = _MaxDate
) / 100

Latest Steel Impact Spread =
VAR _MaxDate = [Latest BCI Date]
RETURN
CALCULATE (
    AVERAGE ( mart_bci_trends[steel_impact_spread] ),
    mart_bci_trends[date_key] = _MaxDate
)

Cumulative Escalation vs Jan 2019 =
VAR _MaxDate = [Latest BCI Date]
RETURN
CALCULATE (
    AVERAGE ( mart_bci_trends[pct_change_vs_2019_jan] ),
    mart_bci_trends[date_key] = _MaxDate
) / 100

Material Rolling 12M Volatility (%) =
VAR _MaxDate = MAX ( mart_material_price_analytics[date_key] )
VAR _MinDate = EDATE ( _MaxDate, -11 )
RETURN
CALCULATE (
    STDEV.S ( mart_material_price_analytics[mom_pct] ),
    DATESBETWEEN ( dim_date[date_key], _MinDate, _MaxDate )
) / 100

East MY Avg Price Premium (%) =
AVERAGE ( mart_regional_spread[east_premium_pct] ) / 100

Latest East MY Price Premium (%) =
VAR _MaxDate = MAX ( mart_regional_spread[date_key] )
RETURN
CALCULATE (
    AVERAGE ( mart_regional_spread[east_premium_pct] ),
    mart_regional_spread[date_key] = _MaxDate
) / 100
```

### What-If Parameter Setup (Tender & VOP Margin Erosion Simulator)

In **Modeling -> New parameter -> Numeric range**, create 4 parameters:

1. `Contract Value (RM M)`: Min `5`, Max `500`, Increment `5`, Default `50`
2. `Assumed Profit Margin (%)`: Min `2`, Max `20`, Increment `0.5`, Default `8`
3. `Contract Duration (Months)`: Min `12`, Max `36`, Increment `12`, Default `24`
4. `VOP Clause Active`: Min `0`, Max `1`, Increment `1`, Default `0` (`0 = Fixed-Price Lump Sum`, `1 = JKR VOP Protected (80% pass-through)`)

Then add these simulator DAX measures:

```dax
Selected Escalation Risk % (P50) =
SWITCH (
    'Contract Duration (Months)'[Contract Duration (Months) Value],
    12, MEDIAN ( mart_vop_escalation_scenarios[escalation_12m_pct] ) / 100,
    24, MEDIAN ( mart_vop_escalation_scenarios[escalation_24m_pct] ) / 100,
    36, MEDIAN ( mart_vop_escalation_scenarios[escalation_36m_pct] ) / 100,
    MEDIAN ( mart_vop_escalation_scenarios[escalation_24m_pct] ) / 100
)

Selected Escalation Risk % (P90 Stress) =
SWITCH (
    'Contract Duration (Months)'[Contract Duration (Months) Value],
    12, PERCENTILE.INC ( mart_vop_escalation_scenarios[escalation_12m_pct], 0.9 ) / 100,
    24, PERCENTILE.INC ( mart_vop_escalation_scenarios[escalation_24m_pct], 0.9 ) / 100,
    36, PERCENTILE.INC ( mart_vop_escalation_scenarios[escalation_36m_pct], 0.9 ) / 100,
    PERCENTILE.INC ( mart_vop_escalation_scenarios[escalation_24m_pct], 0.9 ) / 100
)

-- Assumes structural/civil materials represent ~45% of total contract value
Contractor Absorbed Cost Impact (RM M) =
VAR _ContractRM = 'Contract Value (RM M)'[Contract Value (RM M) Value]
VAR _MaterialShare = 0.45
VAR _UnhedgedShare = IF ( 'VOP Clause Active'[VOP Clause Active Value] = 1, 0.20, 1.00 )
VAR _StressEsc = [Selected Escalation Risk % (P90 Stress)]
RETURN
_ContractRM * _MaterialShare * _StressEsc * _UnhedgedShare

Post-Escalation Net Margin (%) =
VAR _ContractRM = 'Contract Value (RM M)'[Contract Value (RM M) Value]
VAR _BaseProfitRM = _ContractRM * ( 'Assumed Profit Margin (%)'[Assumed Profit Margin (%) Value] / 100 )
VAR _NetProfitRM = _BaseProfitRM - [Contractor Absorbed Cost Impact (RM M)]
RETURN
DIVIDE ( _NetProfitRM, _ContractRM )
```

---

## 4. Dashboard Layout (3 Pages)

### Page 1: Executive Cost Pulse & Structural Inflation
* **Slicers (Top Bar):** `dim_date[year]`, `dim_region[macro_region]`, `dim_building_category[structural_system]`.
* **KPI Cards:** `Latest BCI (Incl. Steel)`, `Latest BCI YoY %`, `Cumulative Escalation vs Jan 2019`, `Latest Steel Impact Spread`.
* **Visuals:**
  - *Line Chart:* `index_incl_steel` vs `rolling_12m_avg_incl_steel` over time by `macro_region`.
  - *Clustered Bar Chart:* Cumulative escalation since Jan 2019 by `category_label`.
  - *Matrix:* Regional BCI YoY % heatmap (`region_name` x `structural_system`).

### Page 2: Civil Material Volatility & East Malaysia Price Spread
* **Slicers:** `dim_material[material_group]`, `dim_material[is_structural_core]`, `dim_region[macro_region]`.
* **Visuals:**
  - *Scatter Quadrant:* `Cumulative Price Growth %` (Y) vs `Material Rolling 12M Volatility (%)` (X) by `item`.
  - *Clustered Bar Chart:* `Latest East MY Price Premium (%)` by core structural item (`steel_ht_16_25mm`, `cement`, `granite_20mm`, `sand_river`, `brc_a10`, `bitumen_60_70`) split by Sabah vs Sarawak.
  - *Small Multiples Line Chart:* Monthly unit price (`RM`) trends for Sabah vs Sarawak vs Central Peninsular.

### Page 3: Tender Escalation & VOP Margin Erosion Simulator
* **What-If Slicers (Left Panel):** `Contract Value (RM M)`, `Assumed Profit Margin (%)`, `Contract Duration (Months)`, `VOP Clause Active`, plus `region_name` and `category_label`.
* **KPI Cards:** `Selected Escalation Risk % (P50)`, `Selected Escalation Risk % (P90 Stress)`, `Contractor Absorbed Cost Impact (RM M)`, `Post-Escalation Net Margin (%)` (conditional formatting: red if `< 0%`).
* **Visuals:**
  - *Area / Ribbon Chart:* Historical forward 24M escalation (`escalation_24m_pct`) by `tender_start_date` showing COVID & commodity shock windows.
  - *Gauge / Waterfall Visual:* Base Profit Margin (`RM M`) minus Material Cost Escalation (`RM M`) = Net Residual Profit (`RM M`).

---

## 5. KPI Data Dictionary

| KPI / Column | Definition | Source Table |
| :--- | :--- | :--- |
| `index_incl_steel` / `index_excl_steel` | Building Materials Cost Index rebased to `2023-01-01 = 100.0` (JKR specifications & weights). | `mart_bci_trends` |
| `steel_impact_spread` | `index_incl_steel - index_excl_steel` (measures marginal divergence caused by steel reinforcement). | `fact_bci_building` |
| `price_index_2023_base` | Civil material unit price normalized to `2023-01-01 = 100.0` per `(item, region)` for cross-unit comparison. | `mart_material_price_analytics` |
| `east_premium_pct` | `(east_price - peninsular_baseline_price) / peninsular_baseline_price * 100`. | `mart_regional_spread` |
| `escalation_24m_pct` | Forward 24-month % change in `index_incl_steel` from `tender_start_date`. | `mart_vop_escalation_scenarios` |
