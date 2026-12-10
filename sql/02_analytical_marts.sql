-- Analytical Marts (CTEs & Window Functions) for Power BI & Statistical Engine
-- Target Engine: DuckDB SQL

DROP TABLE IF EXISTS mart_bci_trends;
DROP TABLE IF EXISTS mart_material_price_analytics;
DROP TABLE IF EXISTS mart_regional_spread;
DROP TABLE IF EXISTS mart_vop_escalation_scenarios;

-- 1. Building BCI Trends: YoY %, MoM %, Rolling 12M Average, and Cumulative Change vs Jan 2019
CREATE TABLE mart_bci_trends AS
WITH bci_lagged AS (
    SELECT
        f.date_key,
        d.year,
        d.quarter,
        d.month,
        d.era_label,
        f.building,
        b.category_label,
        b.structural_system,
        b.is_piling,
        f.region_name,
        r.macro_region,
        r.is_east_malaysia,
        f.index_excl_steel,
        f.index_incl_steel,
        f.steel_impact_spread,
        LAG(f.index_incl_steel, 1) OVER (
            PARTITION BY f.building, f.region_name ORDER BY f.date_key
        ) AS prev_1m_incl,
        LAG(f.index_incl_steel, 12) OVER (
            PARTITION BY f.building, f.region_name ORDER BY f.date_key
        ) AS prev_12m_incl,
        LAG(f.index_excl_steel, 12) OVER (
            PARTITION BY f.building, f.region_name ORDER BY f.date_key
        ) AS prev_12m_excl,
        AVG(f.index_incl_steel) OVER (
            PARTITION BY f.building, f.region_name
            ORDER BY f.date_key
            ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
        ) AS rolling_12m_avg_incl_steel,
        MAX(CASE WHEN f.date_key = '2019-01-01' THEN f.index_incl_steel END) OVER (
            PARTITION BY f.building, f.region_name
        ) AS jan_2019_incl_steel
    FROM fact_bci_building f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_building_category b ON f.building = b.building
    JOIN dim_region r ON f.region_name = r.region_name
)
SELECT
    date_key,
    year,
    quarter,
    month,
    era_label,
    building,
    category_label,
    structural_system,
    is_piling,
    region_name,
    macro_region,
    is_east_malaysia,
    index_excl_steel,
    index_incl_steel,
    steel_impact_spread,
    ROUND(CAST(100.0 * (index_incl_steel - prev_1m_incl) / NULLIF(prev_1m_incl, 0) AS DOUBLE), 3) AS mom_pct_incl_steel,
    ROUND(CAST(100.0 * (index_incl_steel - prev_12m_incl) / NULLIF(prev_12m_incl, 0) AS DOUBLE), 3) AS yoy_pct_incl_steel,
    ROUND(CAST(100.0 * (index_excl_steel - prev_12m_excl) / NULLIF(prev_12m_excl, 0) AS DOUBLE), 3) AS yoy_pct_excl_steel,
    ROUND(CAST(rolling_12m_avg_incl_steel AS DOUBLE), 4) AS rolling_12m_avg_incl_steel,
    ROUND(CAST(100.0 * (index_incl_steel - jan_2019_incl_steel) / NULLIF(jan_2019_incl_steel, 0) AS DOUBLE), 3) AS pct_change_vs_2019_jan
FROM bci_lagged;

-- 2. Civil Material Price Analytics: YoY %, MoM %, Rolling 12M Avg, and 2023-01 Rebased Index
CREATE TABLE mart_material_price_analytics AS
WITH mat_lagged AS (
    SELECT
        f.date_key,
        d.year,
        d.quarter,
        d.month,
        d.era_label,
        f.item,
        m.material_label,
        m.material_group,
        m.is_structural_core,
        f.unit,
        f.region_name,
        r.macro_region,
        r.is_east_malaysia,
        f.price,
        LAG(f.price, 1) OVER (
            PARTITION BY f.item, f.region_name ORDER BY f.date_key
        ) AS prev_1m_price,
        LAG(f.price, 12) OVER (
            PARTITION BY f.item, f.region_name ORDER BY f.date_key
        ) AS prev_12m_price,
        AVG(f.price) OVER (
            PARTITION BY f.item, f.region_name
            ORDER BY f.date_key
            ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
        ) AS rolling_12m_avg,
        MAX(CASE WHEN f.date_key = '2023-01-01' THEN f.price END) OVER (
            PARTITION BY f.item, f.region_name
        ) AS jan_2023_price
    FROM fact_civil_prices f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_material m ON f.item = m.item
    JOIN dim_region r ON f.region_name = r.region_name
)
SELECT
    date_key,
    year,
    quarter,
    month,
    era_label,
    item,
    material_label,
    material_group,
    is_structural_core,
    unit,
    region_name,
    macro_region,
    is_east_malaysia,
    price,
    ROUND(CAST(100.0 * (price - prev_1m_price) / NULLIF(prev_1m_price, 0) AS DOUBLE), 3) AS mom_pct,
    ROUND(CAST(100.0 * (price - prev_12m_price) / NULLIF(prev_12m_price, 0) AS DOUBLE), 3) AS yoy_pct,
    ROUND(CAST(rolling_12m_avg AS DOUBLE), 4) AS rolling_12m_avg,
    ROUND(CAST(100.0 * price / NULLIF(jan_2023_price, 0) AS DOUBLE), 4) AS price_index_2023_base
FROM mat_lagged;

-- 3. East Malaysia vs Peninsular Baseline Spread
CREATE TABLE mart_regional_spread AS
WITH pen_baseline AS (
    SELECT
        f.date_key,
        f.item,
        f.unit,
        f.region_name AS peninsular_baseline_region,
        f.price AS peninsular_baseline_price
    FROM fact_civil_prices f
    WHERE f.region_name IN ('Central', 'Peninsular Malaysia')
),
east_prices AS (
    SELECT
        f.date_key,
        d.year,
        d.era_label,
        f.item,
        m.material_label,
        m.material_group,
        m.is_structural_core,
        f.unit,
        f.region_name AS east_region_name,
        r.macro_region AS east_macro_region,
        f.price AS east_price
    FROM fact_civil_prices f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_material m ON f.item = m.item
    JOIN dim_region r ON f.region_name = r.region_name
    WHERE r.is_east_malaysia = 1
)
SELECT
    e.date_key,
    e.year,
    e.era_label,
    e.item,
    e.material_label,
    e.material_group,
    e.is_structural_core,
    e.unit,
    e.east_region_name,
    e.east_macro_region,
    p.peninsular_baseline_region,
    e.east_price,
    p.peninsular_baseline_price,
    ROUND(CAST(e.east_price - p.peninsular_baseline_price AS DOUBLE), 4) AS price_diff_rm,
    ROUND(CAST(100.0 * (e.east_price - p.peninsular_baseline_price) / NULLIF(p.peninsular_baseline_price, 0) AS DOUBLE), 3) AS east_premium_pct
FROM east_prices e
JOIN pen_baseline p
  ON e.date_key = p.date_key
 AND e.item = p.item;

-- 4. VOP Forward Escalation Scenarios (Simulating Fixed-Price Tender Risk from tender_start_date)
CREATE TABLE mart_vop_escalation_scenarios AS
WITH forward_horizon AS (
    SELECT
        f.date_key AS tender_start_date,
        d.year AS tender_start_year,
        d.era_label AS tender_era_label,
        f.building,
        b.category_label,
        b.structural_system,
        b.is_piling,
        f.region_name,
        r.macro_region,
        r.is_east_malaysia,
        f.index_incl_steel AS index_at_start,
        LEAD(f.index_incl_steel, 12) OVER (
            PARTITION BY f.building, f.region_name ORDER BY f.date_key
        ) AS index_at_12m,
        LEAD(f.index_incl_steel, 24) OVER (
            PARTITION BY f.building, f.region_name ORDER BY f.date_key
        ) AS index_at_24m,
        LEAD(f.index_incl_steel, 36) OVER (
            PARTITION BY f.building, f.region_name ORDER BY f.date_key
        ) AS index_at_36m
    FROM fact_bci_building f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_building_category b ON f.building = b.building
    JOIN dim_region r ON f.region_name = r.region_name
    WHERE f.index_incl_steel IS NOT NULL
)
SELECT
    tender_start_date,
    tender_start_year,
    tender_era_label,
    building,
    category_label,
    structural_system,
    is_piling,
    region_name,
    macro_region,
    is_east_malaysia,
    index_at_start,
    index_at_12m,
    index_at_24m,
    index_at_36m,
    ROUND(CAST(100.0 * (index_at_12m - index_at_start) / NULLIF(index_at_start, 0) AS DOUBLE), 3) AS escalation_12m_pct,
    ROUND(CAST(100.0 * (index_at_24m - index_at_start) / NULLIF(index_at_start, 0) AS DOUBLE), 3) AS escalation_24m_pct,
    ROUND(CAST(100.0 * (index_at_36m - index_at_start) / NULLIF(index_at_start, 0) AS DOUBLE), 3) AS escalation_36m_pct
FROM forward_horizon;
