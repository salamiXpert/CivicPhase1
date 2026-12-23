-- Q09: the same complaints in one row: how many, median age, share older than 90 days.
WITH o AS (
    SELECT date_diff('day', f.reg_ts, (SELECT as_of FROM meta)) AS age_days
    FROM fact_complaint f WHERE f.in_measures AND f.category = 'LEAKAGE' AND f.outcome = 'OPEN_OVERDUE')
SELECT count(*) AS n, median(age_days) AS median_age_days, 90 AS age_cutoff_days,
       100.0 * count(*) FILTER (WHERE age_days > 90) / count(*) AS pct_older_than_90_days,
       count(*) FILTER (WHERE age_days > 90) AS n_older_than_90_days,
       (SELECT CAST(as_of AS DATE) FROM meta) AS as_of_date
FROM o;
