-- =============================================================================
-- Malaysia Civil & Structural Cost Intelligence — 18 Business SQL Queries
-- Engine: DuckDB SQL (operating on Star Schema & Analytical Marts)
-- =============================================================================

-- Q01: Latest Building BCI Escalation vs Jan 2019 by Macro Region & Structural System
WITH latest_bci AS (
    SELECT MAX(date_key) AS max_date FROM mart_bci_trends
)
SELECT
    m.macro_region,
    m.structural_system,
    COUNT(*) AS series_count,
    ROUND(AVG(m.index_incl_steel), 2) AS avg_latest_bci,
    ROUND(AVG(m.pct_change_vs_2019_jan), 2) AS avg_pct_vs_jan2019,
    ROUND(MAX(m.pct_change_vs_2019_jan), 2) AS max_pct_vs_jan2019
FROM mart_bci_trends m
CROSS JOIN latest_bci l
WHERE m.date_key = l.max_date
  AND m.pct_change_vs_2019_jan IS NOT NULL
GROUP BY m.macro_region, m.structural_system
ORDER BY m.macro_region, avg_pct_vs_jan2019 DESC;

-- Q02: Annual BCI Regime Trajectory by Structural Era (2008-2026)
SELECT
    era_label,
    macro_region,
    structural_system,
    COUNT(*) AS obs,
    ROUND(AVG(index_incl_steel), 2) AS mean_bci_incl_steel,
    ROUND(AVG(yoy_pct_incl_steel), 2) AS mean_yoy_pct,
    ROUND(MAX(yoy_pct_incl_steel), 2) AS peak_yoy_pct
FROM mart_bci_trends
WHERE index_incl_steel IS NOT NULL
GROUP BY era_label, macro_region, structural_system
ORDER BY era_label, macro_region, mean_yoy_pct DESC;

-- Q03: Sub-Regional Peninsular BCI Rankings (Latest Snapshot vs Jan 2019)
WITH latest_bci AS (
    SELECT MAX(date_key) AS max_date FROM mart_bci_trends
)
SELECT
    m.region_name,
    ROUND(AVG(m.index_incl_steel), 2) AS avg_bci_incl_steel,
    ROUND(AVG(m.index_excl_steel), 2) AS avg_bci_excl_steel,
    ROUND(AVG(m.pct_change_vs_2019_jan), 2) AS avg_cum_pct_vs_2019,
    RANK() OVER (ORDER BY AVG(m.pct_change_vs_2019_jan) DESC) AS inflation_rank
FROM mart_bci_trends m
CROSS JOIN latest_bci l
WHERE m.date_key = l.max_date
  AND m.macro_region = 'Peninsular Malaysia'
  AND m.structural_system = 'Reinforced Concrete'
GROUP BY m.region_name
ORDER BY inflation_rank;

-- Q04: Steel-Bar Impact Spread (Incl. Steel minus Excl. Steel) Across Eras
SELECT
    era_label,
    macro_region,
    ROUND(AVG(steel_impact_spread), 3) AS avg_steel_spread,
    ROUND(MIN(steel_impact_spread), 3) AS min_steel_spread,
    ROUND(MAX(steel_impact_spread), 3) AS max_steel_spread,
    ROUND(STDDEV_SAMP(steel_impact_spread), 3) AS std_steel_spread
FROM fact_bci_building f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_region r ON f.region_name = r.region_name
WHERE steel_impact_spread IS NOT NULL
GROUP BY era_label, macro_region
ORDER BY era_label, macro_region;

-- Q05: Top 15 Most Inflated Civil Materials (Jan 2019 to Latest)
WITH latest_mat AS (
    SELECT MAX(date_key) AS max_date FROM mart_material_price_analytics
),
base_2019 AS (
    SELECT item, region_name, price AS price_2019
    FROM mart_material_price_analytics
    WHERE date_key = '2019-01-01'
),
curr AS (
    SELECT m.item, m.material_group, m.region_name, m.price AS price_latest
    FROM mart_material_price_analytics m
    CROSS JOIN latest_mat l
    WHERE m.date_key = l.max_date
)
SELECT
    c.item,
    c.material_group,
    COUNT(*) AS region_series,
    ROUND(AVG(100.0 * (c.price_latest - b.price_2019) / NULLIF(b.price_2019, 0)), 2) AS avg_cum_growth_pct
FROM curr c
JOIN base_2019 b ON c.item = b.item AND c.region_name = b.region_name
GROUP BY c.item, c.material_group
ORDER BY avg_cum_growth_pct DESC
LIMIT 15;

-- Q06: Top 15 Most Volatile Civil Materials (Monthly % Std Dev, 2019+)
SELECT
    item,
    material_group,
    COUNT(*) AS monthly_obs,
    ROUND(STDDEV_SAMP(mom_pct), 3) AS mom_volatility_pct,
    ROUND(QUANTILE_CONT(ABS(mom_pct), 0.95), 3) AS p95_abs_mom_pct
FROM mart_material_price_analytics
WHERE date_key >= '2019-01-01'
  AND mom_pct IS NOT NULL
GROUP BY item, material_group
ORDER BY mom_volatility_pct DESC
LIMIT 15;

-- Q07: Latest East Malaysia vs Peninsular Baseline Price Premiums (Core Structural Materials)
WITH latest_per_pair AS (
    SELECT
        item,
        east_macro_region,
        MAX(date_key) AS snapshot_date
    FROM mart_regional_spread
    WHERE item IN ('steel_ht_16_25mm', 'cement', 'granite_20mm', 'sand_river', 'brc_a10', 'bitumen_60_70')
    GROUP BY item, east_macro_region
)
SELECT
    s.item,
    s.unit,
    s.east_macro_region,
    l.snapshot_date,
    ROUND(AVG(s.peninsular_baseline_price), 2) AS peninsular_rm,
    ROUND(AVG(s.east_price), 2) AS east_rm,
    ROUND(AVG(s.price_diff_rm), 2) AS diff_rm,
    ROUND(AVG(s.east_premium_pct), 2) AS east_premium_pct
FROM mart_regional_spread s
JOIN latest_per_pair l
  ON s.item = l.item
 AND s.east_macro_region = l.east_macro_region
 AND s.date_key = l.snapshot_date
GROUP BY s.item, s.unit, s.east_macro_region, l.snapshot_date
ORDER BY s.item, s.east_macro_region;

-- Q08: Sarawak River Sand vs Quarry Granite Structural Divergence by Era
SELECT
    era_label,
    east_macro_region,
    item,
    COUNT(*) AS obs,
    ROUND(AVG(peninsular_baseline_price), 2) AS avg_peninsular_rm,
    ROUND(AVG(east_price), 2) AS avg_east_rm,
    ROUND(AVG(east_premium_pct), 2) AS avg_premium_pct
FROM mart_regional_spread
WHERE item IN ('sand_river', 'granite_20mm')
GROUP BY era_label, east_macro_region, item
ORDER BY item, east_macro_region, era_label;

-- Q09: Top 15 Single-Month Material Price Shocks (MoM % Jumps >= 15%)
SELECT
    date_key,
    item,
    material_group,
    region_name,
    macro_region,
    ROUND(price, 2) AS price_rm,
    mom_pct,
    yoy_pct
FROM mart_material_price_analytics
WHERE mom_pct IS NOT NULL
ORDER BY ABS(mom_pct) DESC
LIMIT 15;

-- Q10: VOP Forward 12M / 24M / 36M Escalation Percentiles by Macro Region (RC & Steel Frame)
SELECT
    macro_region,
    COUNT(escalation_24m_pct) AS obs_24m,
    ROUND(QUANTILE_CONT(escalation_12m_pct, 0.50), 2) AS p50_12m_pct,
    ROUND(QUANTILE_CONT(escalation_24m_pct, 0.50), 2) AS p50_24m_pct,
    ROUND(QUANTILE_CONT(escalation_24m_pct, 0.90), 2) AS p90_24m_pct,
    ROUND(MAX(escalation_24m_pct), 2) AS max_24m_pct,
    ROUND(QUANTILE_CONT(escalation_36m_pct, 0.90), 2) AS p90_36m_pct
FROM mart_vop_escalation_scenarios
WHERE structural_system IN ('Reinforced Concrete', 'Steel Frame')
  AND escalation_24m_pct IS NOT NULL
GROUP BY macro_region
ORDER BY p90_24m_pct DESC;

-- Q11: VOP 24-Month Escalation Exposure by Tender Start Era
SELECT
    tender_era_label,
    COUNT(escalation_24m_pct) AS obs_24m,
    ROUND(QUANTILE_CONT(escalation_24m_pct, 0.50), 2) AS p50_24m_pct,
    ROUND(QUANTILE_CONT(escalation_24m_pct, 0.90), 2) AS p90_24m_pct,
    ROUND(MAX(escalation_24m_pct), 2) AS max_24m_pct,
    ROUND(100.0 * SUM(CASE WHEN escalation_24m_pct >= 15.0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_windows_gt_15pct
FROM mart_vop_escalation_scenarios
WHERE structural_system IN ('Reinforced Concrete', 'Steel Frame')
  AND escalation_24m_pct IS NOT NULL
GROUP BY tender_era_label
ORDER BY tender_era_label;

-- Q12: Top 10 Worst 24-Month Tender Start Windows in Malaysian BCI History
SELECT
    tender_start_date,
    category_label,
    region_name,
    macro_region,
    ROUND(index_at_start, 2) AS bci_start,
    ROUND(index_at_24m, 2) AS bci_24m,
    escalation_24m_pct
FROM mart_vop_escalation_scenarios
WHERE structural_system IN ('Reinforced Concrete', 'Steel Frame')
  AND escalation_24m_pct IS NOT NULL
ORDER BY escalation_24m_pct DESC
LIMIT 10;

-- Q13: Building Category VOP Sensitivity Ranking (RC vs Steel Frame vs Timber)
SELECT
    category_label,
    structural_system,
    COUNT(escalation_24m_pct) AS obs_24m,
    ROUND(QUANTILE_CONT(escalation_24m_pct, 0.50), 2) AS median_24m_pct,
    ROUND(QUANTILE_CONT(escalation_24m_pct, 0.90), 2) AS p90_24m_pct,
    ROUND(MAX(escalation_24m_pct), 2) AS max_24m_pct
FROM mart_vop_escalation_scenarios
WHERE escalation_24m_pct IS NOT NULL
GROUP BY category_label, structural_system
ORDER BY p90_24m_pct DESC;

-- Q14: Simulated RM 50M Lump-Sum Contract Margin Erosion at P90 Escalation (45% Material Share)
WITH p90_exposure AS (
    SELECT
        macro_region,
        QUANTILE_CONT(escalation_24m_pct, 0.90) / 100.0 AS p90_esc_rate
    FROM mart_vop_escalation_scenarios
    WHERE structural_system IN ('Reinforced Concrete', 'Steel Frame')
      AND escalation_24m_pct IS NOT NULL
    GROUP BY macro_region
)
SELECT
    macro_region,
    ROUND(p90_esc_rate * 100.0, 2) AS p90_24m_escalation_pct,
    ROUND(50.0 * 0.45 * p90_esc_rate, 2) AS fixed_price_absorbed_rm_m,
    ROUND(50.0 * 0.45 * p90_esc_rate * 0.20, 2) AS vop_80pct_absorbed_rm_m,
    ROUND(8.0 - (100.0 * 0.45 * p90_esc_rate), 2) AS residual_margin_no_vop_pct
FROM p90_exposure
ORDER BY fixed_price_absorbed_rm_m DESC;

-- Q15: Material Group Rebased Price Index (Jan 2023 = 100) at Latest Snapshot
WITH latest_mat AS (
    SELECT MAX(date_key) AS max_date FROM mart_material_price_analytics
)
SELECT
    m.material_group,
    COUNT(*) AS series_count,
    ROUND(AVG(m.price_index_2023_base), 2) AS avg_index_2023_100,
    ROUND(AVG(m.yoy_pct), 2) AS avg_yoy_pct
FROM mart_material_price_analytics m
CROSS JOIN latest_mat l
WHERE m.date_key = l.max_date
  AND m.price_index_2023_base IS NOT NULL
GROUP BY m.material_group
ORDER BY avg_index_2023_100 DESC;

-- Q16: Intra-Peninsular Sub-Regional Spread (Central vs North vs East) for Core Materials
WITH latest_mat AS (
    SELECT MAX(date_key) AS max_date FROM mart_material_price_analytics
)
SELECT
    m.item,
    m.unit,
    MAX(CASE WHEN m.region_name = 'Central' THEN m.price END) AS central_rm,
    MAX(CASE WHEN m.region_name = 'North' THEN m.price END) AS north_rm,
    MAX(CASE WHEN m.region_name = 'East' THEN m.price END) AS east_coast_rm
FROM mart_material_price_analytics m
CROSS JOIN latest_mat l
WHERE m.date_key = l.max_date
  AND m.item IN ('steel_ht_16_25mm', 'cement', 'granite_20mm', 'sand_river', 'brc_a10')
  AND m.region_name IN ('Central', 'North', 'East')
GROUP BY m.item, m.unit
ORDER BY m.item;

-- Q17: East Malaysia Intra-City Dispersion (KK/Sandakan/Tawau & Kuching/Sibu/Miri)
WITH latest_mat AS (
    SELECT MAX(date_key) AS max_date FROM mart_material_price_analytics
)
SELECT
    m.macro_region,
    m.region_name,
    MAX(CASE WHEN m.item = 'steel_ht_16_25mm' THEN m.price END) AS rebar_ht_16_25_rm_t,
    MAX(CASE WHEN m.item = 'cement' THEN m.price END) AS cement_50kg_rm,
    MAX(CASE WHEN m.item = 'granite_20mm' THEN m.price END) AS granite_20mm_rm_t,
    MAX(CASE WHEN m.item = 'sand_river' THEN m.price END) AS sand_river_rm_t
FROM mart_material_price_analytics m
CROSS JOIN latest_mat l
WHERE m.date_key = l.max_date
  AND m.is_east_malaysia = 1
  AND m.region_name IN ('Kota Kinabalu', 'Sandakan', 'Tawau', 'Kuching', 'Sibu', 'Miri')
GROUP BY m.macro_region, m.region_name
ORDER BY m.macro_region, m.region_name;

-- Q18: Post-Rebase (2023–2026) Structural Cost Momentum by Year
SELECT
    year,
    macro_region,
    ROUND(AVG(index_incl_steel), 2) AS avg_bci_incl_steel,
    ROUND(AVG(yoy_pct_incl_steel), 2) AS avg_yoy_pct,
    ROUND(AVG(steel_impact_spread), 3) AS avg_steel_spread
FROM mart_bci_trends
WHERE year >= 2023
  AND structural_system IN ('Reinforced Concrete', 'Steel Frame')
GROUP BY year, macro_region
ORDER BY year, macro_region;
