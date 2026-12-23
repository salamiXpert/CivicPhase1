-- Q02: the whole year in one row, and how far the two worst zones are from the rest.
-- "rest" = every other leakage complaint, UNALLOCATED included.
-- z_vs_rest = how many standard errors the worst zone's miss rate sits above the rest's (z-test).
-- excess_misses = misses in the worst zones over what the rest's rate would give for the same volume.
-- Dashboard: Complaint type = Leakage, all zones: "Closed within time allowed" (= within_pct).
WITH t AS (
    SELECT count(*) AS n, count(*) FILTER (WHERE missed) AS missed,
           count(*) FILTER (WHERE outcome = 'WITHIN_TIME') AS within,
           count(*) FILTER (WHERE outcome = 'LATE') AS late,
           count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE') AS open_overdue
    FROM leak),
w AS (SELECT sum(n) AS n, sum(missed) AS missed FROM leak_zone WHERE zone IN (SELECT zone FROM worst_zones)),
r AS (SELECT sum(n) AS n, sum(missed) AS missed FROM leak_zone WHERE zone NOT IN (SELECT zone FROM worst_zones)),
rr AS (SELECT min(missed * 100.0 / n) AS lo, max(missed * 100.0 / n) AS hi
       FROM leak_zone WHERE zone NOT IN (SELECT zone FROM worst_zones)),
zs AS (
    SELECT min((lz.missed * 1.0 / lz.n - r.missed * 1.0 / r.n)
               / sqrt(lz.missed * 1.0 / lz.n * (1 - lz.missed * 1.0 / lz.n) / lz.n
                      + r.missed * 1.0 / r.n * (1 - r.missed * 1.0 / r.n) / r.n)) AS z_min
    FROM leak_zone lz, r WHERE lz.zone IN (SELECT zone FROM worst_zones)),
al AS (SELECT allowed_hours FROM dim_category WHERE category = 'LEAKAGE')
SELECT t.n, t.within, t.late, t.open_overdue, t.missed,
       100.0 * t.missed / t.n AS miss_pct, 100.0 * t.within / t.n AS within_pct,
       100.0 * t.late / t.n AS late_pct, 100.0 * t.open_overdue / t.n AS open_overdue_pct,
       100.0 * t.late / t.missed AS late_share_of_misses,
       100.0 * t.open_overdue / t.missed AS open_share_of_misses,
       (SELECT string_agg(zone, ' and ' ORDER BY zone) FROM worst_zones) AS worst_zones,
       w.n AS worst_n, w.missed AS worst_missed, 100.0 * w.missed / w.n AS worst_pct,
       r.n AS rest_n, r.missed AS rest_missed, 100.0 * r.missed / r.n AS rest_pct,
       rr.lo AS rest_min_pct, rr.hi AS rest_max_pct, zs.z_min AS z_vs_rest,
       w.missed - (r.missed * 1.0 / r.n) * w.n AS excess_misses,
       100.0 * (w.missed - (r.missed * 1.0 / r.n) * w.n) / t.missed AS excess_share_of_misses,
       al.allowed_hours,
       (SELECT count(DISTINCT zone) FROM leak WHERE zone <> 'UNALLOCATED') AS zone_count
FROM t, w, r, rr, zs, al;
