"""Data layer for the dashboard (R25-R28). No Streamlit in here, so it can be tested and reused.

The dashboard reads only data/marts/*.parquet, which hold no names or phone numbers, so it can be
hosted without the raw files. Every figure comes from measures.measure_sql: the same definitions
the tables, the findings report and a query written in front of the client use.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import duckdb

from . import measures
from .config import SQL_DIR, data_dir

MART_TABLES = ["meta", "dim_category", "dim_zone", "dim_calendar", "fact_complaint", "agg_daily"]


class DashboardDataError(RuntimeError):
    pass


def connect(data: Path | None = None) -> duckdb.DuckDBPyConnection:
    """An in-memory database loaded from the marts, with the open-complaint-day view re-created
    from the same documented SQL file the build uses."""
    marts = (data or data_dir()) / "marts"
    missing = [t for t in MART_TABLES if not (marts / f"{t}.parquet").exists()]
    if missing:
        raise DashboardDataError(f"no built data found in {marts} (missing {', '.join(missing)}): "
                                 "run `python -m civicpulse rebuild` first")
    con = duckdb.connect()
    for t in MART_TABLES:
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_parquet('{(marts / (t + '.parquet')).as_posix()}')")
    con.execute((SQL_DIR / "60_open_complaint_day.sql").read_text(encoding="utf-8"))
    return con


@dataclass(frozen=True)
class Options:
    date_min: date
    date_max: date
    as_of: str
    categories: tuple[str, ...]
    zones: tuple[str, ...]


def options(con) -> Options:
    d0, d1 = con.execute("SELECT min(cal_date), max(cal_date) FROM dim_calendar").fetchone()
    as_of = str(con.execute("SELECT as_of FROM meta").fetchone()[0])
    cats = [r[0] for r in con.execute(
        "SELECT DISTINCT category FROM fact_complaint WHERE in_measures ORDER BY 1").fetchall()]
    zones = [r[0] for r in con.execute(
        "SELECT DISTINCT zone_reporting, "
        "CASE WHEN zone_reporting = 'UNALLOCATED' THEN 999 ELSE CAST(regexp_extract(zone_reporting, '[0-9]+', 0) AS INT) END n "
        "FROM fact_complaint WHERE in_measures ORDER BY n").fetchall()]
    return Options(d0, d1, as_of, tuple(cats), tuple(zones))


@dataclass(frozen=True)
class Filters:
    date_from: date
    date_to: date
    categories: tuple[str, ...]
    zones: tuple[str, ...]


def queries(f: Filters, opt: Options) -> dict[str, str]:
    """The five queries behind the dashboard. A filter that selects everything is left out so the
    query shown to the client stays short."""
    flt = {"date": (f.date_from.isoformat(), f.date_to.isoformat()),
           "category": None if set(f.categories) == set(opt.categories) else list(f.categories),
           "zone": None if set(f.zones) == set(opt.zones) else list(f.zones)}
    return {
        "kpi": measures.measure_sql("cohort", [], filters=flt),
        "zones": measures.measure_sql("cohort", ["zone"], filters=flt),
        "months": measures.measure_sql("cohort", ["reg_month"], filters=flt),
        "flow": measures.measure_sql("flow", ["date"], filters=flt),
        "backlog": measures.measure_sql("backlog", ["date"], filters=flt),
    }
