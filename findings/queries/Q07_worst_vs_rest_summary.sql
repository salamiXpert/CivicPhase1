-- Q07: in how many of the months was the miss rate higher in the two worst zones than elsewhere?
WITH m AS (
    SELECT reg_month,
           1.0 * count(*) FILTER (WHERE missed AND zone IN (SELECT zone FROM worst_zones))
               / count(*) FILTER (WHERE zone IN (SELECT zone FROM worst_zones)) AS w,
           1.0 * count(*) FILTER (WHERE missed AND zone NOT IN (SELECT zone FROM worst_zones))
               / count(*) FILTER (WHERE zone NOT IN (SELECT zone FROM worst_zones)) AS r
    FROM leak GROUP BY reg_month)
SELECT count(*) AS months, count(*) FILTER (WHERE w > r) AS months_worst_higher FROM m;
