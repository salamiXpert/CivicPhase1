# Measure definitions

Generated from `src/civicpulse/measures.py`, the only place measures are defined. Run `python -m civicpulse measures --set NAME --by DIMS --sql` to see the exact query.

## cohort  (table `m_cohort`)

Complaints grouped by the month they were registered (rule 1), as at as_of.

Base: `fact_complaint WHERE in_measures`. Dimensions: reg_month, category, zone.

| Measure | Meaning | SQL |
|---|---|---|
| `registered` | Complaints registered | `count(*)` |
| `closed` | Of those, closed (CLOSE_DT present) | `count(*) FILTER (WHERE is_closed)` |
| `open` | Of those, still open at as_of | `count(*) FILTER (WHERE NOT is_closed)` |
| `ttc_median_h` | Median hours from registration to close, closed complaints only | `median(hours_to_close)` |
| `ttc_p90_h` | 90th percentile of the same, linear interpolation | `quantile_cont(hours_to_close, 0.9)` |
| `within_time` | Closed within the time allowed on the complaint's own clock | `count(*) FILTER (WHERE outcome = 'WITHIN_TIME')` |
| `late` | Closed after the time allowed | `count(*) FILTER (WHERE outcome = 'LATE')` |
| `open_overdue` | Still open and already past the time allowed | `count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE')` |
| `open_not_due` | Still open but still inside the time allowed | `count(*) FILTER (WHERE outcome = 'OPEN_NOT_DUE')` |
| `no_target` | Category has no time allowed (e.g. tanker requests) | `count(*) FILTER (WHERE outcome = 'NO_TARGET')` |
| `pct_within_time` | within_time as a percentage of complaints that have a time allowed. Same denominator as the regulator's return (registered); still-open complaints count as not yet within time | `100.0 * count(*) FILTER (WHERE outcome = 'WITHIN_TIME') / NULLIF(count(*) FILTER (WHERE outcome <> 'NO_TARGET'), 0)` |

## backlog  (table `m_backlog_daily`)

Complaints open at the end of each day, and how old they are then (R14).

Base: `v_open_complaint_day`. Dimensions: date, category, zone.

| Measure | Meaning | SQL |
|---|---|---|
| `open_eod` | Complaints open at the end of the day | `count(*)` |
| `median_age_h` | Median age in hours of those complaints | `median(age_hours)` |
| `p90_age_h` | 90th percentile age in hours | `quantile_cont(age_hours, 0.9)` |
| `oldest_age_h` | Age in hours of the oldest open complaint | `max(age_hours)` |
| `open_lt_1d` | Open complaints with lt 1d age | `count(*) FILTER (WHERE age_hours < 24)` |
| `open_1_3d` | Open complaints with 1 3d age | `count(*) FILTER (WHERE age_hours >= 24 AND age_hours < 72)` |
| `open_3_7d` | Open complaints with 3 7d age | `count(*) FILTER (WHERE age_hours >= 72 AND age_hours < 168)` |
| `open_7_30d` | Open complaints with 7 30d age | `count(*) FILTER (WHERE age_hours >= 168 AND age_hours < 720)` |
| `open_gt_30d` | Open complaints with gt 30d age | `count(*) FILTER (WHERE age_hours >= 720)` |

## flow  (table `m_flow_daily`)

Daily opened, closed and open-at-end-of-day (R9, R11).

Base: `agg_daily`. Dimensions: date, category, zone.

| Measure | Meaning | SQL |
|---|---|---|
| `opened` | Complaints registered that day | `CAST(sum(opened) AS BIGINT)` |
| `closed` | Complaints closed that day | `CAST(sum(closed) AS BIGINT)` |
| `open_eod` | Complaints still open at the end of the day | `CAST(sum(open_eod) AS BIGINT)` |

