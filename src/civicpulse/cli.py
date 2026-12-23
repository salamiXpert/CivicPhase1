"""Command line. One command per month loads it; `rebuild` does everything from the raw files."""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

import duckdb
import polars as pl

from . import dash_data, findings, measures, review, runlog, warehouse
from .config import FILENAME_RE, TARGETS_FILENAME, data_dir
from .load import load_month, stage_paths


def _print_run(r: runlog.RunRecord) -> None:
    if r.status == "LOADED":
        print(f"{r.month}  LOADED  read={r.rows_read:>6}  loaded={r.rows_loaded:>6}  "
              f"set_aside={r.rows_set_aside:>5}  corrected={r.rows_corrected:>5}  {r.seconds:.2f}s"
              + (f"  WARN: {'; '.join(r.warnings)}" if r.warnings else ""))
    else:
        print(f"{r.file}  FAILED  {r.error}")


def check_accounting(data: Path, expect_total: int | None = None) -> bool:
    """R6 / acceptance 1: for every month, rows read = rows loaded + rows set aside, checked
    against the files on disk, not only against the log."""
    ok, total = True, 0
    for r in runlog.latest_per_month(stage_paths(data, "x")["log"]):
        clean = pl.read_parquet(stage_paths(data, r["month"])["clean"]).height
        rej = pl.read_parquet(stage_paths(data, r["month"])["rejects"]).height
        good = r["rows_read"] == clean + rej and r["balanced"] and clean == r["rows_loaded"]
        ok &= good
        total += r["rows_read"]
        print(f"  {r['month']}: read {r['rows_read']} = loaded {clean} + set aside {rej}  {'OK' if good else 'MISMATCH'}")
    print(f"  total rows read: {total}")
    if expect_total is not None and total != expect_total:
        print(f"  expected {expect_total}: MISMATCH")
        ok = False
    return ok


def cmd_load(a) -> int:
    rc = 0
    for f in a.files:
        r = load_month(f, data_dir())
        _print_run(r)
        rc |= r.status != "LOADED"
    return rc


def cmd_build(a) -> int:
    res = warehouse.build(as_of=a.as_of, targets=Path(a.targets) if getattr(a, "targets", None) else None)
    print(f"built as at {res['as_of']}")
    for t, n in res["tables"].items():
        print(f"  {t:<18}{n:>9} rows")
    return 0


def cmd_rebuild(a) -> int:
    data, raw = data_dir(), Path(a.raw or data_dir() / "raw")
    files = sorted(p for p in raw.glob("KJSL_complaints_*.csv") if re.match(FILENAME_RE, p.name))
    if not files:
        print(f"no monthly files found in {raw}", file=sys.stderr)
        return 1
    for sub in ("stage", "marts"):
        shutil.rmtree(data / sub, ignore_errors=True)
    (data / "warehouse.duckdb").unlink(missing_ok=True)
    print(f"loading {len(files)} files from {raw}")
    rc = cmd_load(argparse.Namespace(files=files))
    if rc:
        return rc
    print("building tables")
    cmd_build(argparse.Namespace(as_of=a.as_of, targets=raw / TARGETS_FILENAME))
    print("accounting")
    return 0 if check_accounting(data, a.expect_total) else 1


def cmd_runlog(a) -> int:
    recs = runlog.read(stage_paths(data_dir(), "x")["log"])
    if not recs:
        print("run log is empty")
        return 0
    df = runlog.to_frame(recs).drop("file_sha256", "run_id", "pipeline_version", "error")
    with pl.Config(tbl_rows=200, tbl_cols=20, fmt_str_lengths=80, tbl_width_chars=250):
        print(df)
    return 0


def cmd_check(a) -> int:
    return 0 if check_accounting(data_dir(), a.expect_total) else 1


def cmd_measures(a) -> int:
    by = a.by.split(",") if a.by else None
    sql = measures.measure_sql(a.set, by, a.zone_level)
    if a.sql:
        print(sql)
        return 0
    con = duckdb.connect(str(data_dir() / "warehouse.duckdb"), read_only=True)
    df = con.execute(sql).pl()
    with pl.Config(tbl_rows=a.limit, tbl_cols=30, tbl_width_chars=250):
        print(df.with_columns(pl.col(pl.Float64).round(1)))
    return 0


def cmd_review_figures(a) -> int:
    con = dash_data.connect()
    text = review.markdown(review.compute(con), dash_data.options(con).as_of, review.fingerprint())
    if a.write:
        Path(a.write).write_text(text, encoding="utf-8")
        print(f"written {a.write}")
    else:
        print(text)
    return 0


def cmd_findings(a) -> int:
    try:
        r = findings.build(Path(a.out) if a.out else None)
    except findings.StoryChanged as exc:
        print(f"findings not written: the data no longer supports the report text: {exc}", file=sys.stderr)
        return 1
    print(f"written {a.out or 'findings'}/report.md, numbers.csv and chart_data/ "
          f"({len(r['used'])} numbers, {len(r['charts'])} charts)")
    return 0


def cmd_docs(a) -> int:
    print(measures.definitions_markdown())
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="civicpulse")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("load", help="load one or more monthly files (any order, safe to repeat)")
    s.add_argument("files", nargs="+")
    s.set_defaults(fn=cmd_load)
    s = sub.add_parser("build", help="build dimensions, fact, daily table and measures from loaded months")
    s.add_argument("--as-of", help="override export time, e.g. '2026-11-30 12:00:00'")
    s.add_argument("--targets", help=f"path to the targets file (default: data/raw/{TARGETS_FILENAME})")
    s.set_defaults(fn=cmd_build)
    s = sub.add_parser("rebuild", help="everything from the raw files, one command (acceptance 8)")
    s.add_argument("--raw")
    s.add_argument("--as-of")
    s.add_argument("--expect-total", type=int, default=None, help="e.g. 31845")
    s.set_defaults(fn=cmd_rebuild)
    s = sub.add_parser("runlog", help="show the run log")
    s.set_defaults(fn=cmd_runlog)
    s = sub.add_parser("check", help="rows read = loaded + set aside, per month, against files on disk")
    s.add_argument("--expect-total", type=int, default=None)
    s.set_defaults(fn=cmd_check)
    s = sub.add_parser("measures", help="query a measure set, or print its SQL")
    s.add_argument("--set", choices=list(measures.SETS), default="cohort")
    s.add_argument("--by", help="comma-separated dimensions, e.g. reg_month,category")
    s.add_argument("--zone-level", choices=["reporting", "recorded"], default="reporting")
    s.add_argument("--sql", action="store_true", help="print the query instead of running it")
    s.add_argument("--limit", type=int, default=60)
    s.set_defaults(fn=cmd_measures)
    s = sub.add_parser("review-figures", help="the three dry-run review figures with reproducing queries")
    s.add_argument("--write", help="write markdown to this path instead of printing")
    s.set_defaults(fn=cmd_review_figures)
    s = sub.add_parser("findings", help="regenerate the findings report text, numbers and chart data")
    s.add_argument("--out", help="output folder (default: findings/)")
    s.set_defaults(fn=cmd_findings)
    s = sub.add_parser("docs", help="print measure definitions as markdown")
    s.set_defaults(fn=cmd_docs)
    a = p.parse_args(argv)
    return a.fn(a)
