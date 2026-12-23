-- Q01: leakage complaints by zone: how many, how many missed the target, and how sure we can be.
-- miss_lo / miss_hi = 95% range for the true miss rate (Wilson interval, z = 1.96).
-- Dashboard: Complaint type = Leakage; the zone table shows "Within time allowed" (= 100 - miss_pct).
WITH z AS (
    SELECT zone, n, missed, late, open_overdue,
           missed * 1.0 / n AS p, 1.96 * 1.96 AS z2
    FROM leak_zone)
SELECT zone, n, missed, late, open_overdue,
       100 * p                                                        AS miss_pct,
       100 * ((p + z2 / (2 * n)) - 1.96 * sqrt(p * (1 - p) / n + z2 / (4 * n * n))) / (1 + z2 / n) AS miss_lo,
       100 * ((p + z2 / (2 * n)) + 1.96 * sqrt(p * (1 - p) / n + z2 / (4 * n * n))) / (1 + z2 / n) AS miss_hi,
       100 * late * 1.0 / n                                           AS late_pct,
       100 * open_overdue * 1.0 / n                                   AS open_overdue_pct,
       100 - 100 * p                                                  AS within_pct,
       rank() OVER (ORDER BY p DESC)                                  AS rank_miss,
       rank() OVER (ORDER BY late * 1.0 / n DESC)                     AS rank_late,
       zone IN (SELECT zone FROM worst_zones)                         AS is_worst
FROM z
ORDER BY miss_pct DESC;
