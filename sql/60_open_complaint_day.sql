-- v_open_complaint_day: one row per complaint per day on which it is still open at the end of the
-- day, with its age then (R14). A complaint registered on day D and closed on day C is open at the
-- end of every day from D up to, but not including, C. The last day is capped at as_of.
-- Row count equals agg_daily.open_eod summed over categories and zones: tested.
CREATE OR REPLACE VIEW v_open_complaint_day AS
SELECT f.complaint_id, d.cal_date, f.category, f.zone, f.zone_reporting,
       date_diff('second', f.reg_ts, LEAST(d.cal_date + INTERVAL 1 DAY, (SELECT as_of FROM meta))) / 3600.0 AS age_hours
FROM fact_complaint f
JOIN dim_calendar d
  ON d.cal_date >= f.reg_date AND (f.close_date IS NULL OR d.cal_date < f.close_date)
WHERE f.in_measures;
