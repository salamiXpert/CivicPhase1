-- agg_daily (R9): per day, category and zone: complaints opened, closed, and still open at the
-- end of the day. Billing is excluded (rule 4).
--   opened   = complaints registered that day
--   closed   = complaints whose CLOSE_DT falls on that day
--   open_eod = running total of opened - closed, i.e. registered on or before the day and not
--              closed on or before it
CREATE OR REPLACE TABLE agg_daily AS
WITH combos AS (SELECT DISTINCT category, zone, zone_reporting FROM fact_complaint WHERE in_measures),
grid AS (SELECT d.cal_date, c.category, c.zone, c.zone_reporting FROM dim_calendar d CROSS JOIN combos c),
o  AS (SELECT reg_date   AS cal_date, category, zone, count(*) AS n
       FROM fact_complaint WHERE in_measures GROUP BY ALL),
cl AS (SELECT close_date AS cal_date, category, zone, count(*) AS n
       FROM fact_complaint WHERE in_measures AND close_date IS NOT NULL GROUP BY ALL)
SELECT g.cal_date, g.category, g.zone, g.zone_reporting,
       CAST(COALESCE(o.n, 0)  AS BIGINT) AS opened,
       CAST(COALESCE(cl.n, 0) AS BIGINT) AS closed,
       CAST(SUM(COALESCE(o.n, 0) - COALESCE(cl.n, 0))
            OVER (PARTITION BY g.category, g.zone ORDER BY g.cal_date) AS BIGINT) AS open_eod
FROM grid g
LEFT JOIN o  ON o.cal_date  = g.cal_date AND o.category  = g.category AND o.zone  = g.zone
LEFT JOIN cl ON cl.cal_date = g.cal_date AND cl.category = g.category AND cl.zone = g.zone
ORDER BY g.cal_date, g.category, g.zone;
