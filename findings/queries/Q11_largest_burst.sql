-- Q11: the largest number of leakage complaints registered in one zone within any six-hour window.
-- A burst main would show up here as dozens of complaints (the BRD describes 30 to 200). If the
-- largest group is small, bursts are not distorting the zone ranking.
WITH w AS (
    SELECT a.complaint_id, a.zone, count(*) AS c
    FROM leak a JOIN leak b
      ON a.zone = b.zone AND b.reg_ts >= a.reg_ts AND b.reg_ts < a.reg_ts + INTERVAL 6 HOUR
    GROUP BY a.complaint_id, a.zone)
SELECT max(c) AS largest_group, 6 AS window_hours,
       (SELECT zone FROM w ORDER BY c DESC, zone LIMIT 1) AS where_zone
FROM w;
