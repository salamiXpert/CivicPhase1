# Review figures: dry run

Data: the twelve monthly files as loaded (fingerprint `260fb511c125`), figures as at 2026-11-30 09:14.
Command to reproduce all three: `python -m civicpulse review-figures`.

At the review the client chooses three figures and a query for each is written in front of them (acceptance 3). These three are the rehearsal. Each was computed two ways, from the shared measure definitions and from a plain query on `fact_complaint`, and the two agree exactly.

| # | Figure | Value |
|---|---|---|
| F1 | Leakage: share closed within the time allowed, all 12 months, all zones | **80.2%** |
| F2 | No water: 90th percentile time to close, complaints registered in October 2026 | **43.7 hours** |
| F3 | Open backlog at the end of 31 October 2026, all complaint types and zones | **2,860 complaints** |

## F1. Leakage: share closed within the time allowed, all 12 months, all zones

Question: Of all leakage complaints, what share were closed within 24 working hours?

Answer: **80.2%**

Plain query (the one to write live):

```sql
SELECT 100.0 * count(*) FILTER (WHERE outcome = 'WITHIN_TIME')
       / count(*) FILTER (WHERE outcome <> 'NO_TARGET')
FROM fact_complaint
WHERE in_measures AND category = 'LEAKAGE';
```

Same figure from the shared measure definitions (what the dashboard runs):

```sql
SELECT count(*) AS registered,
       count(*) FILTER (WHERE is_closed) AS closed,
       count(*) FILTER (WHERE NOT is_closed) AS open,
       median(hours_to_close) AS ttc_median_h,
       quantile_cont(hours_to_close, 0.9) AS ttc_p90_h,
       count(*) FILTER (WHERE outcome = 'WITHIN_TIME') AS within_time,
       count(*) FILTER (WHERE outcome = 'LATE') AS late,
       count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE') AS open_overdue,
       count(*) FILTER (WHERE outcome = 'OPEN_NOT_DUE') AS open_not_due,
       count(*) FILTER (WHERE outcome = 'NO_TARGET') AS no_target,
       100.0 * count(*) FILTER (WHERE outcome = 'WITHIN_TIME') / NULLIF(count(*) FILTER (WHERE outcome <> 'NO_TARGET'), 0) AS pct_within_time
FROM fact_complaint
WHERE in_measures
  AND category IN ('LEAKAGE');
```

## F2. No water: 90th percentile time to close, complaints registered in October 2026

Question: Nine in ten no-water complaints registered in October were closed within how many hours?

Answer: **43.7 hours**

Plain query (the one to write live):

```sql
SELECT quantile_cont(hours_to_close, 0.9)
FROM fact_complaint
WHERE in_measures AND category = 'NO WATER'
  AND reg_date BETWEEN DATE '2026-10-01' AND DATE '2026-10-31'
  AND close_ts IS NOT NULL;
```

Same figure from the shared measure definitions (what the dashboard runs):

```sql
SELECT count(*) AS registered,
       count(*) FILTER (WHERE is_closed) AS closed,
       count(*) FILTER (WHERE NOT is_closed) AS open,
       median(hours_to_close) AS ttc_median_h,
       quantile_cont(hours_to_close, 0.9) AS ttc_p90_h,
       count(*) FILTER (WHERE outcome = 'WITHIN_TIME') AS within_time,
       count(*) FILTER (WHERE outcome = 'LATE') AS late,
       count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE') AS open_overdue,
       count(*) FILTER (WHERE outcome = 'OPEN_NOT_DUE') AS open_not_due,
       count(*) FILTER (WHERE outcome = 'NO_TARGET') AS no_target,
       100.0 * count(*) FILTER (WHERE outcome = 'WITHIN_TIME') / NULLIF(count(*) FILTER (WHERE outcome <> 'NO_TARGET'), 0) AS pct_within_time
FROM fact_complaint
WHERE in_measures
  AND category IN ('NO WATER')
  AND reg_date BETWEEN DATE '2026-10-01' AND DATE '2026-10-31';
```

## F3. Open backlog at the end of 31 October 2026, all complaint types and zones

Question: How many complaints were still open when 31 October ended?

Answer: **2,860 complaints**

Plain query (the one to write live):

```sql
SELECT count(*)
FROM fact_complaint
WHERE in_measures AND reg_date <= DATE '2026-10-31'
  AND (close_date IS NULL OR close_date > DATE '2026-10-31');
```

Same figure from the shared measure definitions (what the dashboard runs):

```sql
SELECT cal_date AS date,
       count(*) AS open_eod,
       median(age_hours) AS median_age_h,
       quantile_cont(age_hours, 0.9) AS p90_age_h,
       max(age_hours) AS oldest_age_h,
       count(*) FILTER (WHERE age_hours < 24) AS open_lt_1d,
       count(*) FILTER (WHERE age_hours >= 24 AND age_hours < 72) AS open_1_3d,
       count(*) FILTER (WHERE age_hours >= 72 AND age_hours < 168) AS open_3_7d,
       count(*) FILTER (WHERE age_hours >= 168 AND age_hours < 720) AS open_7_30d,
       count(*) FILTER (WHERE age_hours >= 720) AS open_gt_30d
FROM v_open_complaint_day
WHERE cal_date BETWEEN DATE '2026-10-31' AND DATE '2026-10-31'
GROUP BY cal_date
ORDER BY 1;
```

## Figures chosen at the review

| # | Figure the client chose | Query written live | Result | Matches dashboard? | Client initials |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
