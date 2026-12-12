"""Measures (R10-R14): each one is defined exactly once, here, and computed in one place.

A measure is a SQL aggregate expression over a base relation. `measure_sql` turns the definitions
into a query for any cut, so the dashboard, the findings report and a query written live in front
of the client all run the same expressions (R28). `python -m civicpulse measures --sql` prints it.

Conventions
  * Billing complaints are excluded everywhere (business rule 4); the base relations already are.
  * Zone means zone_reporting (ZONE 7A and 7B folded into ZONE 7) unless --zone-level recorded.
  * Percentages are stored unrounded; round at display (one decimal; whole numbers for the return).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import duckdb

AGE_BUCKETS = {
    "open_lt_1d": "age_hours < 24",
    "open_1_3d": "age_hours >= 24 AND age_hours < 72",
    "open_3_7d": "age_hours >= 72 AND age_hours < 168",
    "open_7_30d": "age_hours >= 168 AND age_hours < 720",
    "open_gt_30d": "age_hours >= 720",
}


@dataclass(frozen=True)
class MeasureSet:
    name: str
    table: str
    base: str
    description: str
    date_col: str = "cal_date"                            # column a date filter applies to
    fixed: dict[str, str] = field(default_factory=dict)   # dimensions always present
    cube: dict[str, str] = field(default_factory=dict)    # dimensions that also roll up to 'ALL'
    measures: dict[str, tuple[str, str]] = field(default_factory=dict)  # name -> (meaning, SQL)


COHORT = MeasureSet(
    name="cohort", table="m_cohort", base="fact_complaint WHERE in_measures",
    description="Complaints grouped by the month they were registered (rule 1), as at as_of.",
    date_col="reg_date",
    cube={"reg_month": "reg_month", "category": "category", "zone": "{zone}"},
    measures={
        "registered": ("Complaints registered", "count(*)"),
        "closed": ("Of those, closed (CLOSE_DT present)", "count(*) FILTER (WHERE is_closed)"),
        "open": ("Of those, still open at as_of", "count(*) FILTER (WHERE NOT is_closed)"),
        "ttc_median_h": ("Median hours from registration to close, closed complaints only",
                         "median(hours_to_close)"),
        "ttc_p90_h": ("90th percentile of the same, linear interpolation",
                      "quantile_cont(hours_to_close, 0.9)"),
        "within_time": ("Closed within the time allowed on the complaint's own clock",
                        "count(*) FILTER (WHERE outcome = 'WITHIN_TIME')"),
        "late": ("Closed after the time allowed", "count(*) FILTER (WHERE outcome = 'LATE')"),
        "open_overdue": ("Still open and already past the time allowed",
                         "count(*) FILTER (WHERE outcome = 'OPEN_OVERDUE')"),
        "open_not_due": ("Still open but still inside the time allowed",
                         "count(*) FILTER (WHERE outcome = 'OPEN_NOT_DUE')"),
        "no_target": ("Category has no time allowed (e.g. tanker requests)",
                      "count(*) FILTER (WHERE outcome = 'NO_TARGET')"),
        "pct_within_time": (
            "within_time as a percentage of complaints that have a time allowed. Same denominator "
            "as the regulator's return (registered); still-open complaints count as not yet within time",
            "100.0 * count(*) FILTER (WHERE outcome = 'WITHIN_TIME') "
            "/ NULLIF(count(*) FILTER (WHERE outcome <> 'NO_TARGET'), 0)"),
    },
)

BACKLOG = MeasureSet(
    name="backlog", table="m_backlog_daily", base="v_open_complaint_day",
    description="Complaints open at the end of each day, and how old they are then (R14).",
    fixed={"date": "cal_date"}, cube={"category": "category", "zone": "{zone}"},
    measures={
        "open_eod": ("Complaints open at the end of the day", "count(*)"),
        "median_age_h": ("Median age in hours of those complaints", "median(age_hours)"),
        "p90_age_h": ("90th percentile age in hours", "quantile_cont(age_hours, 0.9)"),
        "oldest_age_h": ("Age in hours of the oldest open complaint", "max(age_hours)"),
        **{k: (f"Open complaints with {k.replace('open_', '').replace('_', ' ')} age",
               f"count(*) FILTER (WHERE {v})") for k, v in AGE_BUCKETS.items()},
    },
)

FLOW = MeasureSet(
    name="flow", table="m_flow_daily", base="agg_daily",
    description="Daily opened, closed and open-at-end-of-day (R9, R11).",
    fixed={"date": "cal_date"}, cube={"category": "category", "zone": "{zone}"},
    measures={
        "opened": ("Complaints registered that day", "CAST(sum(opened) AS BIGINT)"),
        "closed": ("Complaints closed that day", "CAST(sum(closed) AS BIGINT)"),
        "open_eod": ("Complaints still open at the end of the day", "CAST(sum(open_eod) AS BIGINT)"),
    },
)

SETS = {s.name: s for s in (COHORT, BACKLOG, FLOW)}


def _lit(v: str) -> str:
    return "'" + str(v).replace("'", "''") + "'"


def _filter_sql(ms: MeasureSet, zone_col: str, filters: dict | None) -> list[str]:
    """WHERE conditions for a filter dict: {"date": (from, to), "category": [...], "zone": [...]}.
    The date filter is on registration date for `cohort`, on the calendar day for the daily sets."""
    out = []
    for key, val in (filters or {}).items():
        if val is None:
            continue
        if key == "date":
            d0, d1 = (date.fromisoformat(str(x)) for x in val)
            out.append(f"{ms.date_col} BETWEEN DATE {_lit(d0)} AND DATE {_lit(d1)}")
        elif key in ("category", "zone"):
            col = "category" if key == "category" else zone_col
            out.append(f"{col} IN ({', '.join(_lit(v) for v in val)})" if val else "FALSE")
        else:
            raise ValueError(f"unknown filter {key!r}; use date, category or zone")
    return out


def measure_sql(name: str, by: list[str] | None = None, zone_level: str = "reporting",
                filters: dict | None = None) -> str:
    """SQL for one measure set. by=None gives the materialised table (every cut, rolled up to
    'ALL'); by=[...] gives exactly that cut; by=[] gives one grand-total row. `filters` narrows
    the rows first. The text returned is exactly what is run, so it can be shown and re-run."""
    ms = SETS[name]
    zone = "zone_reporting" if zone_level == "reporting" else "zone"
    dims = {d: c.replace("{zone}", zone) for d, c in {**ms.fixed, **ms.cube}.items()}
    meas = ",\n       ".join(f"{sql} AS {m}" for m, (_, sql) in ms.measures.items())
    base, _, where = ms.base.partition(" WHERE ")
    conds = ([where] if where else []) + _filter_sql(ms, zone, filters)
    where_sql = ("\nWHERE " + "\n  AND ".join(conds)) if conds else ""
    if by is None:
        sel = [f"{dims[d]} AS {d}" for d in ms.fixed] + \
              [f"COALESCE(CAST({dims[d]} AS VARCHAR), 'ALL') AS {d}" for d in ms.cube]
        group = ", ".join(list(dict.fromkeys(dims[d] for d in ms.fixed)) +
                          ([f"CUBE({', '.join(dims[d] for d in ms.cube)})"] if ms.cube else []))
    else:
        bad = [d for d in by if d not in dims]
        if bad:
            raise ValueError(f"unknown dimension(s) {bad}; choose from {list(dims)}")
        sel = [f"{dims[d]} AS {d}" for d in by]
        group = ", ".join(dims[d] for d in by)
    head = ", ".join(sel) + ",\n       " if sel else ""
    tail = (f"\nGROUP BY {group}\nORDER BY {', '.join(str(i + 1) for i in range(len(sel)))}"
            if group else "")
    return f"SELECT {head}{meas}\nFROM {base}{where_sql}{tail}"


def materialise(con: duckdb.DuckDBPyConnection) -> list[str]:
    for ms in SETS.values():
        con.execute(f"CREATE OR REPLACE TABLE {ms.table} AS {measure_sql(ms.name)}")
    return [ms.table for ms in SETS.values()]


def definitions_markdown() -> str:
    out = ["# Measure definitions", "",
           "Generated from `src/civicpulse/measures.py`, the only place measures are defined. "
           "Run `python -m civicpulse measures --set NAME --by DIMS --sql` to see the exact query.", ""]
    for ms in SETS.values():
        out += [f"## {ms.name}  (table `{ms.table}`)", "", ms.description, "",
                f"Base: `{ms.base}`. Dimensions: {', '.join(list(ms.fixed) + list(ms.cube))}.", "",
                "| Measure | Meaning | SQL |", "|---|---|---|"]
        out += [f"| `{m}` | {d} | `{s}` |" for m, (d, s) in ms.measures.items()]
        out.append("")
    return "\n".join(out)
