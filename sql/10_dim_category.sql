-- dim_category: one row per complaint category, with the time allowed and the clock it runs on.
-- Source: the client's targets file (R18). Categories that appear in the data but have no target
-- (BILLING, TANKER REQUEST) are kept with has_target = false. BILLING is flagged is_billing and is
-- excluded from every measure (business rule 4).
CREATE OR REPLACE TABLE dim_category AS
WITH t AS (
    SELECT upper(trim(COMP_TYPE))                 AS category,
           CAST(TIME_ALLOWED_HRS AS DOUBLE)       AS allowed_hours,
           upper(trim(CLOCK))                     AS clock
    FROM read_csv('{{targets}}', delim = ',', header = true, all_varchar = true)
),
seen AS (SELECT DISTINCT category FROM read_parquet('{{clean_glob}}', union_by_name = true)),
every AS (SELECT category FROM seen UNION SELECT category FROM t)
SELECT e.category,
       t.allowed_hours,
       t.clock,
       t.category IS NOT NULL   AS has_target,
       e.category = 'BILLING'   AS is_billing
FROM every e LEFT JOIN t ON t.category = e.category
ORDER BY e.category;
