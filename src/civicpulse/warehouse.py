"""Organising (R8, R9): build dimension, fact and daily tables from the clean Parquet with the
documented SQL in sql/, then materialise the measures and export every table to Parquet."""
from __future__ import annotations

import shutil
from pathlib import Path

import duckdb

from . import measures
from .config import SQL_DIR, TARGETS_FILENAME, WORK_END, WORK_START, config_dir, data_dir

TABLES = ["meta", "dim_category", "dim_zone", "dim_calendar", "fact_complaint", "agg_daily"]


class BuildError(RuntimeError):
    pass


def build(data: Path | None = None, as_of: str | None = None, targets: Path | None = None) -> dict:
    data = data or data_dir()
    targets = targets or data / "raw" / TARGETS_FILENAME
    clean_glob = (data / "stage" / "clean" / "month=*.parquet").as_posix()
    if not list((data / "stage" / "clean").glob("month=*.parquet")):
        raise BuildError("no loaded months found: run `load` first")
    if not targets.exists():
        raise BuildError(f"targets file not found: {targets}")

    db = data / "warehouse.duckdb"
    db.parent.mkdir(parents=True, exist_ok=True)
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    if as_of is None:
        as_of = str(con.execute(
            f"SELECT greatest(max(reg_ts), max(close_ts)) FROM read_parquet('{clean_glob}', union_by_name=true)"
        ).fetchone()[0])
    params = {"as_of": as_of, "clean_glob": clean_glob, "targets": targets.as_posix(),
              "holidays": (config_dir() / "holidays.csv").as_posix(),
              "work_start": WORK_START, "work_end": WORK_END}
    for f in sorted(SQL_DIR.glob("[0-9]*.sql")):
        sql = f.read_text(encoding="utf-8")
        for k, v in params.items():
            sql = sql.replace("{{" + k + "}}", v)
        con.execute(sql)
        if f.name.startswith("10_"):
            bad = con.execute("SELECT category, clock FROM dim_category WHERE has_target AND "
                              "(clock NOT IN ('WORKING','24X7') OR allowed_hours IS NULL)").fetchall()
            if bad:
                raise BuildError(f"targets file has an unusable row: {bad}")

    n, d = con.execute("SELECT count(*), count(DISTINCT complaint_id) FROM fact_complaint").fetchone()
    if n != d:
        raise BuildError(f"{n - d} complaint numbers appear in more than one month; each month must "
                         "own its complaints (see decision log D7)")
    tables = TABLES + measures.materialise(con)
    marts = data / "marts"
    shutil.rmtree(marts, ignore_errors=True)
    marts.mkdir(parents=True)
    for t in tables:
        con.execute(f"COPY {t} TO '{(marts / (t + '.parquet')).as_posix()}' (FORMAT parquet)")
    counts = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables}
    con.close()
    return {"as_of": as_of, "tables": counts}
