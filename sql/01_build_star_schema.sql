-- Star Schema Construction for Malaysia Structural Cost Escalation & VOP Monitor
-- Target Engine: DuckDB SQL

DROP TABLE IF EXISTS fact_bci_building;
DROP TABLE IF EXISTS fact_civil_prices;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_region;
DROP TABLE IF EXISTS dim_building_category;
DROP TABLE IF EXISTS dim_material;

CREATE TABLE dim_date (
    date_key    VARCHAR PRIMARY KEY,
    year        INTEGER NOT NULL,
    quarter     INTEGER NOT NULL,
    month       INTEGER NOT NULL,
    year_month  VARCHAR NOT NULL,
    era_label   VARCHAR NOT NULL
);

WITH all_dates AS (
    SELECT DISTINCT CAST(date AS VARCHAR) AS date_key FROM stg_bci_building_peninsular
    UNION
    SELECT DISTINCT CAST(date AS VARCHAR) AS date_key FROM stg_bci_building_sabah_sarawak
    UNION
    SELECT DISTINCT CAST(date AS VARCHAR) AS date_key FROM stg_bci_civil_peninsular
    UNION
    SELECT DISTINCT CAST(date AS VARCHAR) AS date_key FROM stg_bci_civil_sabah_sarawak
)
INSERT INTO dim_date (date_key, year, quarter, month, year_month, era_label)
SELECT
    date_key,
    CAST(EXTRACT(YEAR FROM CAST(date_key AS DATE)) AS INTEGER) AS year,
    CAST(EXTRACT(QUARTER FROM CAST(date_key AS DATE)) AS INTEGER) AS quarter,
    CAST(EXTRACT(MONTH FROM CAST(date_key AS DATE)) AS INTEGER) AS month,
    STRFTIME(CAST(date_key AS DATE), '%Y-%m') AS year_month,
    CASE
        WHEN date_key < '2020-01-01' THEN '2008-2019 Pre-COVID'
        WHEN date_key < '2023-01-01' THEN '2020-2022 COVID & Supply Shock'
        ELSE '2023+ Post-Rebase'
    END AS era_label
FROM all_dates
ORDER BY date_key;

CREATE TABLE dim_region (
    region_name       VARCHAR PRIMARY KEY,
    macro_region      VARCHAR NOT NULL,
    granularity       VARCHAR NOT NULL,
    is_east_malaysia  INTEGER NOT NULL
);

WITH all_regions AS (
    SELECT DISTINCT region AS region_name FROM stg_bci_building_peninsular
    UNION
    SELECT DISTINCT region AS region_name FROM stg_bci_building_sabah_sarawak
    UNION
    SELECT DISTINCT region AS region_name FROM stg_bci_civil_peninsular
    UNION
    SELECT DISTINCT region AS region_name FROM stg_bci_civil_sabah_sarawak
)
INSERT INTO dim_region (region_name, macro_region, granularity, is_east_malaysia)
SELECT
    region_name,
    CASE
        WHEN region_name IN ('Kota Kinabalu', 'Sandakan', 'Tawau', 'Sabah') THEN 'Sabah'
        WHEN region_name IN ('Kuching', 'Sibu', 'Miri', 'Sarawak') THEN 'Sarawak'
        ELSE 'Peninsular Malaysia'
    END AS macro_region,
    CASE
        WHEN region_name IN ('Kota Kinabalu', 'Sandakan', 'Tawau', 'Kuching', 'Sibu', 'Miri') THEN 'City'
        WHEN region_name IN ('Sabah', 'Sarawak') THEN 'State'
        WHEN region_name = 'Peninsular Malaysia' THEN 'Macro-Region'
        ELSE 'Sub-Region'
    END AS granularity,
    CASE
        WHEN region_name IN ('Kota Kinabalu', 'Sandakan', 'Tawau', 'Sabah', 'Kuching', 'Sibu', 'Miri', 'Sarawak') THEN 1
        ELSE 0
    END AS is_east_malaysia
FROM all_regions
ORDER BY is_east_malaysia, macro_region, region_name;

CREATE TABLE dim_building_category (
    building           VARCHAR PRIMARY KEY,
    category_label     VARCHAR NOT NULL,
    structural_system  VARCHAR NOT NULL,
    is_piling          INTEGER NOT NULL,
    in_peninsular      INTEGER NOT NULL,
    in_east_malaysia   INTEGER NOT NULL
);

WITH pen_b AS (
    SELECT DISTINCT building FROM stg_bci_building_peninsular
),
ss_b AS (
    SELECT DISTINCT building FROM stg_bci_building_sabah_sarawak
),
all_b AS (
    SELECT building FROM pen_b
    UNION
    SELECT building FROM ss_b
)
INSERT INTO dim_building_category (
    building, category_label, structural_system, is_piling, in_peninsular, in_east_malaysia
)
SELECT
    a.building,
    CASE a.building
        WHEN 'rc_1_storey' THEN 'Single-Storey RC Building'
        WHEN 'rc_2_4_storey_flat_roof' THEN '2-4 Storey RC (Flat Roof)'
        WHEN 'rc_2_4_storey_pitched_roof' THEN '2-4 Storey RC (Pitched Roof)'
        WHEN 'rc_5_storey_accommodation' THEN '5+ Storey RC (Accommodation)'
        WHEN 'rc_5_storey_office' THEN '5+ Storey RC (Office)'
        WHEN 'rc_piling' THEN 'Reinforced Concrete Piling'
        WHEN 'steel_frame_building' THEN 'Steel Frame Building'
        WHEN 'steel_frame_tower' THEN 'Steel Frame Tower'
        WHEN 'timber_building' THEN 'Timber Building'
        WHEN 'timber_piling' THEN 'Timber Piling'
        ELSE a.building
    END AS category_label,
    CASE
        WHEN a.building LIKE 'rc_%' THEN 'Reinforced Concrete'
        WHEN a.building LIKE 'steel_%' THEN 'Steel Frame'
        WHEN a.building LIKE 'timber_%' THEN 'Timber'
        ELSE 'Other'
    END AS structural_system,
    CASE WHEN a.building LIKE '%piling%' THEN 1 ELSE 0 END AS is_piling,
    CASE WHEN p.building IS NOT NULL THEN 1 ELSE 0 END AS in_peninsular,
    CASE WHEN s.building IS NOT NULL THEN 1 ELSE 0 END AS in_east_malaysia
FROM all_b a
LEFT JOIN pen_b p ON a.building = p.building
LEFT JOIN ss_b s ON a.building = s.building
ORDER BY a.building;

CREATE TABLE dim_material (
    item                VARCHAR PRIMARY KEY,
    unit                VARCHAR NOT NULL,
    material_label      VARCHAR NOT NULL,
    material_group      VARCHAR NOT NULL,
    is_structural_core  INTEGER NOT NULL
);

WITH all_items AS (
    SELECT DISTINCT item, unit FROM stg_bci_civil_peninsular
    UNION
    SELECT DISTINCT item, unit FROM stg_bci_civil_sabah_sarawak
)
INSERT INTO dim_material (item, unit, material_label, material_group, is_structural_core)
SELECT
    item,
    unit,
    REPLACE(UPPER(SUBSTR(item, 1, 1)) || SUBSTR(item, 2), '_', ' ') AS material_label,
    CASE
        WHEN item LIKE 'steel_%' THEN 'Steel Rebar (HT/MS)'
        WHEN item LIKE 'brc_%' THEN 'BRC Fabric Reinforcement'
        WHEN item = 'cement' THEN 'Cement'
        WHEN item IN ('crusher_run', 'limestone_20mm', 'sandstone_20mm')
          OR item LIKE 'granite_%'
          OR item LIKE 'sand_%' THEN 'Aggregates & Sand'
        WHEN item = 'bitumen_60_70' OR item LIKE 'premix_%' THEN 'Bitumen & Premix'
        WHEN item LIKE 'guardrail_%' THEN 'Road Guardrails'
        WHEN item LIKE 'sewer_pipe_%' OR item LIKE 'water_pipe_%' THEN 'Water & Sewer Pipes'
        ELSE 'Other'
    END AS material_group,
    CASE
        WHEN item LIKE 'steel_%'
          OR item LIKE 'brc_%'
          OR item = 'cement'
          OR item IN ('crusher_run', 'limestone_20mm', 'sandstone_20mm')
          OR item LIKE 'granite_%'
          OR item LIKE 'sand_%'
        THEN 1
        ELSE 0
    END AS is_structural_core
FROM all_items
ORDER BY item;

CREATE TABLE fact_bci_building (
    date_key            VARCHAR NOT NULL,
    building            VARCHAR NOT NULL,
    region_name         VARCHAR NOT NULL,
    source_dataset      VARCHAR NOT NULL,
    index_excl_steel    DOUBLE NOT NULL,
    index_incl_steel    DOUBLE,
    steel_impact_spread DOUBLE,
    PRIMARY KEY (date_key, building, region_name),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key),
    FOREIGN KEY (building) REFERENCES dim_building_category (building),
    FOREIGN KEY (region_name) REFERENCES dim_region (region_name)
);

INSERT INTO fact_bci_building (
    date_key, building, region_name, source_dataset, index_excl_steel, index_incl_steel, steel_impact_spread
)
SELECT
    CAST(date AS VARCHAR) AS date_key,
    building,
    region AS region_name,
    'bci_building_peninsular' AS source_dataset,
    CAST(index_excl_steel AS DOUBLE),
    CAST(index_incl_steel AS DOUBLE),
    CASE
        WHEN index_incl_steel IS NOT NULL THEN ROUND(CAST(index_incl_steel - index_excl_steel AS DOUBLE), 4)
        ELSE NULL
    END AS steel_impact_spread
FROM stg_bci_building_peninsular
UNION ALL
SELECT
    CAST(date AS VARCHAR) AS date_key,
    building,
    region AS region_name,
    'bci_building_sabah_sarawak' AS source_dataset,
    CAST(index_excl_steel AS DOUBLE),
    CAST(index_incl_steel AS DOUBLE),
    CASE
        WHEN index_incl_steel IS NOT NULL THEN ROUND(CAST(index_incl_steel - index_excl_steel AS DOUBLE), 4)
        ELSE NULL
    END AS steel_impact_spread
FROM stg_bci_building_sabah_sarawak;

CREATE TABLE fact_civil_prices (
    date_key        VARCHAR NOT NULL,
    item            VARCHAR NOT NULL,
    unit            VARCHAR NOT NULL,
    region_name     VARCHAR NOT NULL,
    source_dataset  VARCHAR NOT NULL,
    price           DOUBLE NOT NULL,
    PRIMARY KEY (date_key, item, region_name),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key),
    FOREIGN KEY (item) REFERENCES dim_material (item),
    FOREIGN KEY (region_name) REFERENCES dim_region (region_name)
);

INSERT INTO fact_civil_prices (
    date_key, item, unit, region_name, source_dataset, price
)
SELECT
    CAST(date AS VARCHAR) AS date_key,
    item,
    unit,
    region AS region_name,
    'bci_civil_peninsular' AS source_dataset,
    CAST(price AS DOUBLE)
FROM stg_bci_civil_peninsular
UNION ALL
SELECT
    CAST(date AS VARCHAR) AS date_key,
    item,
    unit,
    region AS region_name,
    'bci_civil_sabah_sarawak' AS source_dataset,
    CAST(price AS DOUBLE)
FROM stg_bci_civil_sabah_sarawak;
