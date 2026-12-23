-- Q04: the first six months against the last six months (by month registered), all zones.
SELECT half, min(reg_month) AS from_month, max(reg_month) AS to_month,
       count(DISTINCT reg_month) AS months, count(*) AS n,
       count(*) FILTER (WHERE missed) AS missed,
       100.0 * count(*) FILTER (WHERE missed) / count(*) AS miss_pct,
       100.0 * count(*) FILTER (WHERE outcome = 'LATE') / count(*) AS late_pct,
       100.0 * count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE') / count(*) AS open_overdue_pct,
       median(hours_to_close) AS median_hours, quantile_cont(hours_to_close, 0.9) AS p90_hours
FROM leak_half GROUP BY half ORDER BY half DESC;
