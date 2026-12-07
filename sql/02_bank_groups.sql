-- 02_bank_groups.sql
-- Question: How do bank groups (public sector, private, foreign, small finance,
-- payments banks, NBFCs, ...) compare in share of complaints and in
-- complaint conversion ratio?
--
-- Two measures, both from the RBI Ombudsman annual reports:
--   * complaints received at the RBI Ombudsman offices (ORBIOs), by group
--   * complaint conversion ratio (%): complaints a bank group's customers took
--     to the Ombudsman, as a share of all complaints that group received from
--     its customers. LOWER is better (fewer complaints needed escalation).
--     Published for 2020-21 to 2024-25 only, for five bank groups.
--
-- Group levels (dim_entity_group):
--   entity_group  finest name: 'Small finance banks', 'Payments banks', ...
--   series_group  the same in every year, e.g. 'Payments and small finance banks'
--                 (early reports combine the two), so use it for trends
--   sector        Banks / NBFCs / Payment system participants / CICs / Others
--
-- Run:  docker compose exec db psql -U atlas -d complaints_atlas -f /sql/02_bank_groups.sql


CREATE OR REPLACE VIEW v_entity_group_year AS
SELECT y.year, y.year_order, g.entity_group, g.series_group, g.sector,
       f.metric, f.value, f.vs_previous_year,
       f.source_report, f.source_table, f.source_page
FROM fact_complaints f
JOIN dim_year y          USING (year_id)
JOIN dim_entity_group g  USING (entity_group_id)
WHERE f.dimension = 'entity group'
  AND f.geography_id IS NULL;


-- ---------------------------------------------------------------------------
-- Query 1. Share of complaints against BANKS, by bank group, every year.
-- Uses series_group so the groups are the same in every year, and shares
-- within banks only, because 2018-19 covers the Banking Ombudsman Scheme only.
-- ---------------------------------------------------------------------------
\echo
\echo Query 1: share of complaints against banks, by bank group (per cent)
WITH banks AS (
    SELECT year, year_order, series_group, sum(value) AS complaints
    FROM v_entity_group_year
    WHERE metric = 'complaints received at ORBIOs' AND sector = 'Banks'
    GROUP BY year, year_order, series_group
)
SELECT series_group,
       round(100 * sum(complaints) FILTER (WHERE year = '2018-19')
             / sum(sum(complaints) FILTER (WHERE year = '2018-19')) OVER (), 1) AS "2018-19",
       round(100 * sum(complaints) FILTER (WHERE year = '2019-20')
             / sum(sum(complaints) FILTER (WHERE year = '2019-20')) OVER (), 1) AS "2019-20",
       round(100 * sum(complaints) FILTER (WHERE year = '2020-21')
             / sum(sum(complaints) FILTER (WHERE year = '2020-21')) OVER (), 1) AS "2020-21",
       round(100 * sum(complaints) FILTER (WHERE year = '2021-22')
             / sum(sum(complaints) FILTER (WHERE year = '2021-22')) OVER (), 1) AS "2021-22",
       round(100 * sum(complaints) FILTER (WHERE year = '2022-23')
             / sum(sum(complaints) FILTER (WHERE year = '2022-23')) OVER (), 1) AS "2022-23",
       round(100 * sum(complaints) FILTER (WHERE year = '2023-24')
             / sum(sum(complaints) FILTER (WHERE year = '2023-24')) OVER (), 1) AS "2023-24",
       round(100 * sum(complaints) FILTER (WHERE year = '2024-25')
             / sum(sum(complaints) FILTER (WHERE year = '2024-25')) OVER (), 1) AS "2024-25",
       round(100 * sum(complaints) FILTER (WHERE year = '2025-26')
             / sum(sum(complaints) FILTER (WHERE year = '2025-26')) OVER (), 1) AS "2025-26"
FROM banks
GROUP BY series_group
ORDER BY "2025-26" DESC;


-- ---------------------------------------------------------------------------
-- Query 2. Share of ALL complaints by sector (banks vs NBFCs vs others).
-- From 2019-20 only: 2018-19 has no all-scheme table.
-- ---------------------------------------------------------------------------
\echo
\echo Query 2: share of all complaints at ORBIOs, by sector (per cent), 2019-20 onwards
SELECT sector,
       round(100 * sum(value) FILTER (WHERE year = '2019-20')
             / sum(sum(value) FILTER (WHERE year = '2019-20')) OVER (), 1) AS "2019-20",
       round(100 * sum(value) FILTER (WHERE year = '2021-22')
             / sum(sum(value) FILTER (WHERE year = '2021-22')) OVER (), 1) AS "2021-22",
       round(100 * sum(value) FILTER (WHERE year = '2022-23')
             / sum(sum(value) FILTER (WHERE year = '2022-23')) OVER (), 1) AS "2022-23",
       round(100 * sum(value) FILTER (WHERE year = '2025-26')
             / sum(sum(value) FILTER (WHERE year = '2025-26')) OVER (), 1) AS "2025-26"
FROM v_entity_group_year
WHERE metric = 'complaints received at ORBIOs' AND year_order >= 2
GROUP BY sector
ORDER BY "2025-26" DESC;


-- ---------------------------------------------------------------------------
-- Query 3. Complaint conversion ratio by bank group: each year, its rank
-- (1 = lowest ratio = fewest complaints escalated), and the change on the
-- previous year where the years are comparable.
-- ---------------------------------------------------------------------------
\echo
\echo Query 3: complaint conversion ratio (%) by bank group; rank 1 = lowest (best)
SELECT entity_group, year, value AS conversion_ratio_pct,
       rank() OVER (PARTITION BY year ORDER BY value) AS rank_in_year,
       CASE WHEN vs_previous_year = 'comparable'
            THEN round(value - LAG(value) OVER w, 2) END AS change_pct_points,
       vs_previous_year
FROM v_entity_group_year
WHERE metric = 'complaint conversion ratio (%)'
WINDOW w AS (PARTITION BY entity_group ORDER BY year_order)
ORDER BY entity_group, year_order;


-- ---------------------------------------------------------------------------
-- Query 4. Size vs conversion, latest year with both measures (2024-25).
-- A group can receive many complaints at the Ombudsman simply because it is
-- big; the conversion ratio adjusts for that by comparing with the complaints
-- the group handled itself.
-- ---------------------------------------------------------------------------
\echo
\echo Query 4: 2024-25, complaints at ORBIOs vs conversion ratio, by bank group
WITH counts AS (
    SELECT entity_group, value AS complaints,
           round(100 * value / sum(value) OVER (), 1) AS share_of_bank_complaints_pct
    FROM v_entity_group_year
    WHERE metric = 'complaints received at ORBIOs' AND sector = 'Banks' AND year = '2024-25'
),
ratio AS (
    SELECT entity_group, value AS conversion_ratio_pct
    FROM v_entity_group_year
    WHERE metric = 'complaint conversion ratio (%)' AND year = '2024-25'
)
SELECT c.entity_group, c.complaints::int, c.share_of_bank_complaints_pct, r.conversion_ratio_pct
FROM counts c LEFT JOIN ratio r USING (entity_group)
ORDER BY c.complaints DESC;
