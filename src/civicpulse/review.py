"""Review figures (acceptance 3): figures recorded with a query that reproduces them.

Each figure is computed twice: once from the shared measure definitions (the query the dashboard
runs) and once from a plain query written directly against fact_complaint. They must agree to the
last digit, which is also what makes the plain query safe to write live in front of the client.
At the review the client picks the figures; these three are the dry run.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from . import measures, runlog
from .config import data_dir
from .load import stage_paths


@dataclass(frozen=True)
class Figure:
    key: str
    title: str
    question: str
    set: str
    by: list[str]
    filters: dict
    column: str
    plain_sql: str
    decimals: int
    unit: str


FIGURES = [
    Figure("F1", "Leakage: share closed within the time allowed, all 12 months, all zones",
           "Of all leakage complaints, what share were closed within 24 working hours?",
           "cohort", [], {"category": ["LEAKAGE"]}, "pct_within_time",
           """SELECT 100.0 * count(*) FILTER (WHERE outcome = 'WITHIN_TIME')
       / count(*) FILTER (WHERE outcome <> 'NO_TARGET')
FROM fact_complaint
WHERE in_measures AND category = 'LEAKAGE'""", 1, "%"),
    Figure("F2", "No water: 90th percentile time to close, complaints registered in October 2026",
           "Nine in ten no-water complaints registered in October were closed within how many hours?",
           "cohort", [], {"category": ["NO WATER"], "date": ("2026-10-01", "2026-10-31")}, "ttc_p90_h",
           """SELECT quantile_cont(hours_to_close, 0.9)
FROM fact_complaint
WHERE in_measures AND category = 'NO WATER'
  AND reg_date BETWEEN DATE '2026-10-01' AND DATE '2026-10-31'
  AND close_ts IS NOT NULL""", 1, "hours"),
    Figure("F3", "Open backlog at the end of 31 October 2026, all complaint types and zones",
           "How many complaints were still open when 31 October ended?",
           "backlog", ["date"], {"date": ("2026-10-31", "2026-10-31")}, "open_eod",
           """SELECT count(*)
FROM fact_complaint
WHERE in_measures AND reg_date <= DATE '2026-10-31'
  AND (close_date IS NULL OR close_date > DATE '2026-10-31')""", 0, "complaints"),
]


def fingerprint(data=None) -> str:
    """A short hash of the twelve raw files as loaded, so a recorded figure names its data."""
    runs = runlog.latest_per_month(stage_paths(data or data_dir(), "x")["log"])
    return hashlib.sha256("".join(r["file_sha256"] for r in runs).encode()).hexdigest()[:12]


def _scalar(con, sql: str, column: str | None = None):
    cur = con.execute(sql)
    cols = [c[0] for c in cur.description]
    row = cur.fetchone()
    return None if row is None else row[cols.index(column)] if column else row[0]


def compute(con) -> list[dict]:
    out = []
    for f in FIGURES:
        msql = measures.measure_sql(f.set, f.by, filters=f.filters)
        a, b = _scalar(con, msql, f.column), _scalar(con, f.plain_sql)
        if a is None or b is None or abs(float(a) - float(b)) > 1e-9:
            raise AssertionError(f"{f.key}: measure query gives {a}, plain query gives {b}")
        out.append({"figure": f, "value": float(a), "measure_sql": msql})
    return out


def _fmt(v: float, f: Figure) -> str:
    return f"{v:,.{f.decimals}f}%" if f.unit == "%" else f"{v:,.{f.decimals}f} {f.unit}"


def markdown(results: list[dict], as_of: str, fp: str) -> str:
    out = ["# Review figures: dry run",
           "",
           f"Data: the twelve monthly files as loaded (fingerprint `{fp}`), figures as at {as_of[:16]}.",
           "Command to reproduce all three: `python -m civicpulse review-figures`.",
           "",
           "At the review the client chooses three figures and a query for each is written in front of "
           "them (acceptance 3). These three are the rehearsal. Each was computed two ways, from the shared "
           "measure definitions and from a plain query on `fact_complaint`, and the two agree exactly.",
           "",
           "| # | Figure | Value |", "|---|---|---|"]
    out += [f"| {r['figure'].key} | {r['figure'].title} | **{_fmt(r['value'], r['figure'])}** |" for r in results]
    for r in results:
        f = r["figure"]
        out += ["", f"## {f.key}. {f.title}", "", f"Question: {f.question}", "",
                f"Answer: **{_fmt(r['value'], f)}**", "",
                "Plain query (the one to write live):", "", "```sql", f.plain_sql + ";", "```", "",
                "Same figure from the shared measure definitions (what the dashboard runs):", "",
                "```sql", r["measure_sql"] + ";", "```"]
    out += ["", "## Figures chosen at the review", "",
            "| # | Figure the client chose | Query written live | Result | Matches dashboard? | Client initials |",
            "|---|---|---|---|---|---|", "| 1 | | | | | |", "| 2 | | | | | |", "| 3 | | | | | |", ""]
    return "\n".join(out)
