-- Q05: change from the first six months to the last six, in percentage points, with a 95% range
-- (normal approximation for a difference of two proportions). A range that spans zero means the
-- change could be chance.
WITH h AS (
    SELECT half, count(*) AS n,
           count(*) FILTER (WHERE missed) * 1.0 / count(*) AS miss,
           count(*) FILTER (WHERE outcome = 'LATE') * 1.0 / count(*) AS late,
           count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE') * 1.0 / count(*) AS od
    FROM leak_half GROUP BY half),
a AS (SELECT * FROM h WHERE half = 'first'), b AS (SELECT * FROM h WHERE half = 'last')
SELECT 100 * (b.miss - a.miss) AS miss_change,
       100 * (b.miss - a.miss - 1.96 * sqrt(a.miss * (1 - a.miss) / a.n + b.miss * (1 - b.miss) / b.n)) AS miss_change_lo,
       100 * (b.miss - a.miss + 1.96 * sqrt(a.miss * (1 - a.miss) / a.n + b.miss * (1 - b.miss) / b.n)) AS miss_change_hi,
       100 * (b.late - a.late) AS late_change,
       100 * (b.late - a.late - 1.96 * sqrt(a.late * (1 - a.late) / a.n + b.late * (1 - b.late) / b.n)) AS late_change_lo,
       100 * (b.late - a.late + 1.96 * sqrt(a.late * (1 - a.late) / a.n + b.late * (1 - b.late) / b.n)) AS late_change_hi,
       100 * (b.od - a.od) AS open_change,
       100 * (b.od - a.od - 1.96 * sqrt(a.od * (1 - a.od) / a.n + b.od * (1 - b.od) / b.n)) AS open_change_lo,
       100 * (b.od - a.od + 1.96 * sqrt(a.od * (1 - a.od) / a.n + b.od * (1 - b.od) / b.n)) AS open_change_hi
FROM a, b;
