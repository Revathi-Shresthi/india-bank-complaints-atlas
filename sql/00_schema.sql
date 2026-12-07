-- 00_schema.sql
-- Star schema for the India Bank Complaints Atlas.
--
-- A star schema has one FACT table (the numbers) in the middle, joined to
-- small DIMENSION tables (the things you slice by: year, entity group, ...).
--
--                 dim_year
--                    |
--   dim_entity_group - fact_complaints - dim_category
--                    |
--               dim_geography   (empty for now: filled when state-wise tables are extracted)
--
-- This script DROPS and recreates everything, so the loader can be re-run safely.

-- Views made by the analysis files (01_..., 02_...) depend on the tables,
-- so drop them first. Running those files again recreates them.
DROP VIEW IF EXISTS v_category_year;
DROP VIEW IF EXISTS v_entity_group_year;

DROP TABLE IF EXISTS fact_complaints;
DROP TABLE IF EXISTS dim_year;
DROP TABLE IF EXISTS dim_entity_group;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS dim_geography;

-- One row per report year.
CREATE TABLE dim_year (
    year_id       SERIAL PRIMARY KEY,
    year          TEXT NOT NULL UNIQUE,     -- '2024-25'
    period_start  DATE NOT NULL,            -- first day covered
    period_end    DATE NOT NULL,            -- last day covered
    months        INTEGER NOT NULL,
    scheme_era    TEXT NOT NULL,            -- separate schemes / transition / RB-IOS 2021
    year_order    INTEGER NOT NULL UNIQUE   -- 1, 2, 3 ... so years sort correctly
);

-- Who the complaint was against, at three levels:
--   entity_group  finest name, e.g. 'Small finance banks'
--   series_group  a group that exists in every year, for trends,
--                 e.g. 'Payments and small finance banks'
--   sector        Banks / NBFCs / Payment system participants / CICs / Others
-- The category facts use the sector level ('Banks', 'NBFCs', ...).
CREATE TABLE dim_entity_group (
    entity_group_id  SERIAL PRIMARY KEY,
    entity_group     TEXT NOT NULL UNIQUE,
    series_group     TEXT NOT NULL,
    sector           TEXT NOT NULL
);

-- Common complaint categories (see data/category_mapping.csv).
CREATE TABLE dim_category (
    category_id    SERIAL PRIMARY KEY,
    category       TEXT NOT NULL UNIQUE,    -- 'Credit cards', 'Other products and services', ...
    is_product     BOOLEAN NOT NULL         -- FALSE only for the catch-all 'Other' category
);

-- States / UTs. Created now so the schema is complete; loaded later.
CREATE TABLE dim_geography (
    geography_id  SERIAL PRIMARY KEY,
    state_ut      TEXT NOT NULL UNIQUE,
    zone          TEXT
);

-- The numbers. One row per (year, entity group, category, geography, dimension, metric).
-- 'dimension' says how the row is split: 'complaint category' rows and
-- 'entity group' rows describe the SAME complaints in two different ways,
-- so never add rows from different dimensions together.
CREATE TABLE fact_complaints (
    fact_id             SERIAL PRIMARY KEY,
    year_id             INTEGER NOT NULL REFERENCES dim_year,
    entity_group_id     INTEGER NOT NULL REFERENCES dim_entity_group,
    category_id         INTEGER REFERENCES dim_category,      -- NULL for facts not split by category
    geography_id        INTEGER REFERENCES dim_geography,     -- NULL = all India
    dimension           TEXT NOT NULL,                        -- 'complaint category' / 'entity group'
    metric              TEXT NOT NULL,                        -- 'complaints received at ORBIOs' /
                                                              -- 'complaint conversion ratio (%)'
    value               NUMERIC(14, 2) NOT NULL CHECK (value >= 0),
    vs_previous_year    TEXT NOT NULL,                        -- 'comparable' / 'not comparable: ...'
    source_report       TEXT NOT NULL,                        -- every number traces back to
    source_table        TEXT NOT NULL,                        -- a report, a table
    source_page         TEXT NOT NULL,                        -- and a page (PDF page numbers)
    source_page_printed TEXT NOT NULL,
    printed_as          TEXT,                                 -- name(s) as printed in the report
    -- NULLS NOT DISTINCT: two rows with the same keys and NULL geography count as duplicates.
    UNIQUE NULLS NOT DISTINCT (year_id, entity_group_id, category_id, geography_id,
                               dimension, metric)
);

CREATE INDEX ON fact_complaints (dimension, metric, entity_group_id, category_id);
