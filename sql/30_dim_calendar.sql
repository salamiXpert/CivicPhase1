-- dim_calendar: one row per day from the first registration to as_of.
-- A working day is Monday to Saturday and not in config/holidays.csv (R21, business rule 3).
-- work_start / work_end are the working window on that day; NULL on non-working days.
CREATE OR REPLACE TABLE dim_calendar AS
WITH bounds AS (
    SELECT CAST(min(reg_ts) AS DATE) AS d0,
           CAST((SELECT as_of FROM meta) AS DATE) AS d1
    FROM read_parquet('{{clean_glob}}', union_by_name = true)
),
days AS (SELECT CAST(d AS DATE) AS cal_date FROM bounds, generate_series(d0, d1, INTERVAL 1 DAY) AS t(d)),
hol AS (
    SELECT holiday_date, name
    FROM read_csv('{{holidays}}', header = true, columns = {'holiday_date': 'DATE', 'name': 'VARCHAR'})
)
SELECT d.cal_date,
       strftime(d.cal_date, '%Y-%m')                     AS month_key,
       CAST(date_trunc('month', d.cal_date) AS DATE)     AS month_start,
       isodow(d.cal_date)                                AS iso_dow,
       h.holiday_date IS NOT NULL                        AS is_holiday,
       (isodow(d.cal_date) <= 6 AND h.holiday_date IS NULL) AS is_working_day,
       CASE WHEN isodow(d.cal_date) <= 6 AND h.holiday_date IS NULL
            THEN d.cal_date + (SELECT work_start FROM meta) END AS work_start,
       CASE WHEN isodow(d.cal_date) <= 6 AND h.holiday_date IS NULL
            THEN d.cal_date + (SELECT work_end FROM meta) END   AS work_end
FROM days d LEFT JOIN hol h ON h.holiday_date = d.cal_date
ORDER BY d.cal_date;
