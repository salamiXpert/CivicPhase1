-- fact_complaint: one row per loaded complaint.
--
-- Time is measured from registration (business rule 2) to CLOSE_DT. CLOSE_DT is the clock stop
-- (decision D1, pending open point 1). A complaint with no CLOSE_DT is measured up to as_of.
--
--   hours_to_close       calendar hours, registration to close (NULL while open). This is the
--                        "time to close" shown to management.
--   elapsed_clock_hours  hours on the complaint's own clock, used to test the time allowed:
--                        24X7      -> calendar hours
--                        WORKING   -> only 10:00-17:30, Monday to Saturday, holidays excluded
--   outcome              WITHIN_TIME  closed, elapsed <= time allowed
--                        LATE         closed, elapsed >  time allowed
--                        OPEN_OVERDUE still open, already past the time allowed at as_of
--                        OPEN_NOT_DUE still open, still inside the time allowed at as_of
--                        NO_TARGET    category has no time allowed (BILLING, TANKER REQUEST)
CREATE OR REPLACE TABLE fact_complaint AS
WITH c AS (
    SELECT f.*, z.zone_reporting, k.allowed_hours, k.clock, k.has_target, k.is_billing,
           (SELECT as_of FROM meta)                         AS as_of,
           COALESCE(f.close_ts, (SELECT as_of FROM meta))   AS end_ts
    FROM read_parquet('{{clean_glob}}', union_by_name = true) f
    JOIN dim_zone z     ON z.zone = f.zone
    JOIN dim_category k ON k.category = f.category
),
wh AS (   -- hours falling inside the working window, summed day by day
    SELECT c.complaint_id,
           SUM(GREATEST(0, date_diff('second',
                 GREATEST(c.reg_ts, d.work_start), LEAST(c.end_ts, d.work_end)))) / 3600.0 AS working_hours
    FROM c JOIN dim_calendar d
      ON d.is_working_day
     AND d.cal_date BETWEEN CAST(c.reg_ts AS DATE) AND CAST(c.end_ts AS DATE)
    GROUP BY c.complaint_id
),
e AS (
    SELECT c.*,
           GREATEST(0, CASE WHEN c.clock = 'WORKING' THEN COALESCE(wh.working_hours, 0)
                            ELSE date_diff('second', c.reg_ts, c.end_ts) / 3600.0 END) AS elapsed_clock_hours
    FROM c LEFT JOIN wh ON wh.complaint_id = c.complaint_id
)
SELECT complaint_id,
       reg_ts,
       CAST(reg_ts AS DATE)                AS reg_date,
       strftime(reg_ts, '%Y-%m')           AS reg_month,      -- a complaint belongs to its registration month (rule 1)
       close_ts,
       CAST(close_ts AS DATE)              AS close_date,
       category, zone, zone_reporting, locality, status, channels,
       close_ts IS NOT NULL                AS is_closed,
       is_billing,
       NOT is_billing                      AS in_measures,    -- rule 4
       allowed_hours, clock,
       CASE WHEN close_ts IS NOT NULL THEN date_diff('second', reg_ts, close_ts) / 3600.0 END AS hours_to_close,
       elapsed_clock_hours,
       CASE WHEN NOT has_target                                      THEN 'NO_TARGET'
            WHEN close_ts IS NOT NULL AND elapsed_clock_hours <= allowed_hours THEN 'WITHIN_TIME'
            WHEN close_ts IS NOT NULL                                THEN 'LATE'
            WHEN elapsed_clock_hours > allowed_hours                 THEN 'OPEN_OVERDUE'
            ELSE 'OPEN_NOT_DUE' END        AS outcome,
       correction_code, source_file, raw_row_no
FROM e
ORDER BY complaint_id;
