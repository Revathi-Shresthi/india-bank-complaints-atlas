-- 01_category_growth.sql
-- Question: Which complaint categories grew fastest, and which shrank?
--
-- Data: fact_complaints (complaints received at RBI Ombudsman offices) by year,
-- entity group and common complaint category. Source of every number:
-- source_report / source_table / source_page columns.
--
-- Rule used throughout: only compare years where vs_previous_year = 'comparable'.
-- The cleanest window is the RB-IOS years (2022-23 onwards): same scheme,
-- same categories, April-March years. Earlier years cross breaks (overlapping
-- 2020-21 periods, the Nov 2021 scheme change, RBI regrouping in 2021-22).
--
-- Run:  docker compose exec db psql -U atlas -d complaints_atlas -f /sql/01_category_growth.sql


-- A view that joins the star schema back into one readable table.
-- Later queries (and later SQL files) can use it like a table.
CREATE OR REPLACE VIEW v_category_year AS
SELECT y.year, y.year_order, y.scheme_era,
       g.entity_group, c.category, c.is_product,
       f.value AS complaints, f.vs_previous_year,
       f.source_report, f.source_table, f.source_page
FROM fact_complaints f
JOIN dim_year y          USING (year_id)
JOIN dim_entity_group g  USING (entity_group_id)
JOIN dim_category c      USING (category_id)
WHERE f.dimension = 'complaint category'
  AND f.metric = 'complaints received at ORBIOs'
  AND f.geography_id IS NULL;


-- ---------------------------------------------------------------------------
-- Query 1. Growth over the RB-IOS window: first RB-IOS year vs latest year.
-- For each group and category: complaints at the start and end, the change,
-- the % change, and the compound annual growth rate (CAGR).
-- CAGR = (end / start) ^ (1 / number of yearly steps) - 1
-- Categories with fewer than 1,000 complaints at the start are listed but not
-- ranked, because a small base makes % changes jump around.
-- ---------------------------------------------------------------------------
\echo
\echo Query 1: growth over the RB-IOS window (first RB-IOS year to latest year)
WITH win AS (            -- the window: every year from 2022-23 to the latest
    SELECT * FROM v_category_year WHERE year_order >= (
        SELECT year_order FROM dim_year WHERE year = '2022-23')
),
steps AS (               -- first and last year in the window for each group/category
    SELECT entity_group, category,
           min(year_order) AS first_order, max(year_order) AS last_order
    FROM win GROUP BY entity_group, category
),
flags AS (               -- TRUE only if every step after the first year is a fair comparison
    SELECT w.entity_group, w.category,
           bool_and(w.vs_previous_year = 'comparable') AS all_steps_comparable
    FROM win w JOIN steps s USING (entity_group, category)
    WHERE w.year_order > s.first_order
    GROUP BY w.entity_group, w.category
)
SELECT s.entity_group, s.category,
       a.year AS from_year, a.complaints AS from_complaints,
       b.year AS to_year,   b.complaints AS to_complaints,
       b.complaints - a.complaints AS change,
       round(100.0 * (b.complaints - a.complaints) / a.complaints, 1) AS pct_change,
       round(100 * (power(b.complaints::numeric / a.complaints,
                          1.0 / (s.last_order - s.first_order)) - 1), 1) AS cagr_pct,
       CASE WHEN a.complaints < 1000 THEN 'small base: not ranked'
            WHEN NOT f.all_steps_comparable THEN 'break inside window: see vs_previous_year'
            ELSE 'ok' END AS note,
       CASE WHEN a.complaints >= 1000 AND f.all_steps_comparable
            THEN rank() OVER (PARTITION BY s.entity_group, (a.complaints >= 1000 AND f.all_steps_comparable)
                              ORDER BY (b.complaints::numeric / a.complaints) DESC) END AS growth_rank
FROM steps s
JOIN flags f USING (entity_group, category)
JOIN v_category_year a ON a.entity_group = s.entity_group AND a.category = s.category
                      AND a.year_order = s.first_order
JOIN v_category_year b ON b.entity_group = s.entity_group AND b.category = s.category
                      AND b.year_order = s.last_order
ORDER BY s.entity_group, growth_rank NULLS LAST, pct_change DESC;


-- ---------------------------------------------------------------------------
-- Query 2. Year-on-year change for every year, with the comparability flag.
-- LAG() looks at the previous year's row for the same group and category.
-- Where the comparison is not fair, the % change is left blank on purpose.
-- ---------------------------------------------------------------------------
\echo
\echo Query 2: year-on-year change (blank where the years are not comparable)
SELECT entity_group, category, year, complaints,
       LAG(complaints) OVER w AS previous_year_complaints,
       CASE WHEN vs_previous_year = 'comparable'
            THEN round(100.0 * (complaints - LAG(complaints) OVER w)
                       / LAG(complaints) OVER w, 1) END AS yoy_pct,
       vs_previous_year
FROM v_category_year
WHERE entity_group = 'Banks'
WINDOW w AS (PARTITION BY entity_group, category ORDER BY year_order)
ORDER BY category, year_order;


-- ---------------------------------------------------------------------------
-- Query 3. Share of each category in its group's complaints, by year.
-- Shares are less affected by the overall rise in complaints (more customers,
-- easier online filing), so they show which categories gained or lost ground.
-- ---------------------------------------------------------------------------
\echo
\echo Query 3: share of bank complaints by category (per cent), RB-IOS years
SELECT category,
       round(100.0 * sum(complaints) FILTER (WHERE year = '2022-23')
             / sum(sum(complaints) FILTER (WHERE year = '2022-23')) OVER (), 1) AS "2022-23",
       round(100.0 * sum(complaints) FILTER (WHERE year = '2023-24')
             / sum(sum(complaints) FILTER (WHERE year = '2023-24')) OVER (), 1) AS "2023-24",
       round(100.0 * sum(complaints) FILTER (WHERE year = '2024-25')
             / sum(sum(complaints) FILTER (WHERE year = '2024-25')) OVER (), 1) AS "2024-25",
       round(100.0 * sum(complaints) FILTER (WHERE year = '2025-26')
             / sum(sum(complaints) FILTER (WHERE year = '2025-26')) OVER (), 1) AS "2025-26"
FROM v_category_year
WHERE entity_group = 'Banks'
GROUP BY category
ORDER BY "2025-26" DESC;
