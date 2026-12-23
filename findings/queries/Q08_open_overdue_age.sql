-- Q08: how long ago the leakage complaints that are still open past the target were registered,
-- counted to the moment the files were exported (meta.as_of).
WITH o AS (
    SELECT date_diff('day', f.reg_ts, (SELECT as_of FROM meta)) AS age_days
    FROM fact_complaint f WHERE f.in_measures AND f.category = 'LEAKAGE' AND f.outcome = 'OPEN_OVERDUE')
SELECT CASE WHEN age_days <= 30 THEN 'a. up to 30 days'
            WHEN age_days <= 90 THEN 'b. 31 to 90 days'
            WHEN age_days <= 180 THEN 'c. 91 to 180 days'
            ELSE 'd. more than 180 days' END AS age_band,
       count(*) AS n
FROM o GROUP BY 1 ORDER BY 1;
