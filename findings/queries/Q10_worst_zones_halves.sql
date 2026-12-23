-- Q10: first six months against last six months for each of the two worst zones.
SELECT zone, half, count(*) AS n, 100.0 * count(*) FILTER (WHERE missed) / count(*) AS miss_pct
FROM leak_half WHERE zone IN (SELECT zone FROM worst_zones) GROUP BY ALL ORDER BY zone, half DESC;
