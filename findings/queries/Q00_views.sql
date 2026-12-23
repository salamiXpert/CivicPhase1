-- Q00: shared building blocks for the findings queries. Run first; every other query uses these.
--
-- "Missed the leak repair target" = a leakage complaint that was closed after the time allowed
-- (outcome LATE) or is still open past it (outcome OPEN_OVERDUE). The time allowed and the clock
-- (24 working hours for leakage) come from the client's targets file; the outcome is worked out in
-- sql/40_fact_complaint.sql, the same place the dashboard gets it. Billing is excluded.
CREATE OR REPLACE VIEW leak AS
SELECT complaint_id, reg_month, reg_ts, zone_reporting AS zone, outcome, hours_to_close, is_closed,
       outcome IN ('LATE', 'OPEN_OVERDUE') AS missed
FROM fact_complaint
WHERE in_measures AND category = 'LEAKAGE';

-- one row per zone (ZONE 7A and 7B folded into ZONE 7; blank zones are UNALLOCATED)
CREATE OR REPLACE VIEW leak_zone AS
SELECT zone,
       count(*)                                          AS n,
       count(*) FILTER (WHERE missed)                    AS missed,
       count(*) FILTER (WHERE outcome = 'LATE')          AS late,
       count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE')  AS open_overdue
FROM leak GROUP BY zone;

-- the two zones with the highest miss rate (UNALLOCATED is not a zone, so it cannot be one);
-- a tie is broken by zone name so that there are always exactly two
CREATE OR REPLACE VIEW worst_zones AS
SELECT zone, rk FROM (
    SELECT zone, row_number() OVER (ORDER BY missed * 1.0 / n DESC, zone) AS rk
    FROM leak_zone WHERE zone <> 'UNALLOCATED') WHERE rk <= 2;

-- month order, so "first six months" and "last six months" are found from the data
CREATE OR REPLACE VIEW leak_half AS
SELECT l.*, CASE WHEN m.i <= 6 THEN 'first' ELSE 'last' END AS half
FROM leak l
JOIN (SELECT reg_month, row_number() OVER (ORDER BY reg_month) AS i FROM (SELECT DISTINCT reg_month FROM leak)) m
  USING (reg_month);
