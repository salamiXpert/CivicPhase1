-- Q06: month by month, the miss rate in the two worst zones against everywhere else.
SELECT reg_month,
       CASE WHEN zone IN (SELECT zone FROM worst_zones) THEN 'worst' ELSE 'rest' END AS grp,
       count(*) AS n, count(*) FILTER (WHERE missed) AS missed,
       100.0 * count(*) FILTER (WHERE missed) / count(*) AS miss_pct
FROM leak GROUP BY ALL ORDER BY reg_month, grp DESC;
