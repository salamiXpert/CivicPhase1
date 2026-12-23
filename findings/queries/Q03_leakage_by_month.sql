-- Q03: leakage by month registered: volume, misses split into "closed late" and "still open past
-- the target", and time to close for the ones that were closed.
-- Dashboard: Complaint type = Leakage; "Is it getting better or worse?" chart (within time = 100 - miss_pct).
SELECT reg_month, count(*) AS n,
       count(*) FILTER (WHERE missed) AS missed,
       count(*) FILTER (WHERE outcome = 'LATE') AS late,
       count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE') AS open_overdue,
       100.0 * count(*) FILTER (WHERE missed) / count(*) AS miss_pct,
       100.0 * count(*) FILTER (WHERE outcome = 'LATE') / count(*) AS late_pct,
       100.0 * count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE') / count(*) AS open_overdue_pct,
       median(hours_to_close) AS median_hours, quantile_cont(hours_to_close, 0.9) AS p90_hours
FROM leak GROUP BY reg_month ORDER BY reg_month;
