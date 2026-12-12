"""Loading (R1, R2, R3, R6): one monthly file in, a clean partition and a rejects partition out.

Idempotent by construction: each month owns exactly one clean file and one rejects file, written
atomically and replaced as a whole. Loading a month again recomputes the same files, so nothing
is duplicated; the order in which months are loaded does not matter.
"""
from __future__ import annotations

import hashlib
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import polars as pl

from . import checks, runlog
from .config import (EXPECTED_COLUMNS, FILENAME_RE, PIPELINE_VERSION, config_dir, data_dir)
from .contract import clean_schema


def stage_paths(data: Path, month: str) -> dict[str, Path]:
    return {
        "clean": data / "stage" / "clean" / f"month={month}.parquet",
        "rejects": data / "stage" / "rejects" / f"month={month}.parquet",
        "log": data / "stage" / "run_log.jsonl",
    }


def _write_atomic(df: pl.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.write_parquet(tmp)
    os.replace(tmp, path)


def _corrections(month: str) -> tuple[int, str | None]:
    f = config_dir() / "corrections.csv"
    if not f.exists():
        return 0, None
    c = pl.read_csv(f, infer_schema=False).filter(pl.col("file_month") == month)
    if c.height == 0:
        return 0, None
    return int(c["shift_minutes"][0]), c["correction_code"][0]


def _modal_time_warning(prepared: pl.DataFrame) -> list[str]:
    """Most registrations are defaulted to 09:00. If another time dominates, the file's clock is off."""
    ts = prepared.filter(pl.col("reg_ts").is_not_null())
    if ts.height < 200:
        return []
    top = (ts.select(pl.col("reg_ts").dt.strftime("%H:%M").alias("t")).group_by("t").len()
           .sort("len", descending=True).row(0))
    if top[0] != "09:00" and top[1] / ts.height >= 0.10:
        return [f"MODAL_REG_TIME_{top[0]}_NOT_0900: file timestamps may be on a different clock"]
    return []


def load_month(csv_path: str | Path, data: Path | None = None) -> runlog.RunRecord:
    csv_path = Path(csv_path)
    data = data or data_dir()
    t0 = time.perf_counter()
    m = re.match(FILENAME_RE, csv_path.name)
    month = f"{m.group(1)}-{m.group(2)}" if m else "unknown"
    sha = hashlib.sha256(csv_path.read_bytes()).hexdigest() if csv_path.exists() else ""
    rec = runlog.RunRecord(
        run_id=uuid.uuid4().hex[:12], started_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        file=csv_path.name, file_sha256=sha, month=month, status="FAILED", pipeline_version=PIPELINE_VERSION)
    log = stage_paths(data, month)["log"]

    def fail(msg: str) -> runlog.RunRecord:
        rec.error = msg
        rec.seconds = round(time.perf_counter() - t0, 3)
        runlog.append(log, rec)
        return rec

    if not m:
        return fail(f"file name must look like KJSL_complaints_YYYY_MM.csv, got {csv_path.name}")
    if not csv_path.exists():
        return fail("file not found")
    try:
        raw = pl.read_csv(csv_path, infer_schema=False, encoding="utf8-lossy")
    except Exception as exc:  # unreadable file: nothing is loaded and any earlier partition stays
        return fail(f"cannot read file: {exc}")
    missing = [c for c in EXPECTED_COLUMNS if c not in raw.columns]
    if missing:
        return fail(f"missing columns: {', '.join(missing)}")

    maps = checks.load_maps(config_dir())
    shift, code = _corrections(month)
    prepared = checks.prepare(raw, month, csv_path.name, maps, shift, code)
    clean, rejects = checks.split(prepared)

    rec.rows_read, rec.rows_loaded, rec.rows_set_aside = raw.height, clean.height, rejects.height
    rec.balanced = rec.rows_read == rec.rows_loaded + rec.rows_set_aside
    if not rec.balanced:
        return fail("rows read != rows loaded + rows set aside; nothing written")

    cats = sorted({c for c in maps.type_map.values() if c != "TEST"})
    try:
        clean_schema(cats).validate(clean)
    except Exception as exc:
        return fail(f"loaded rows break the data contract; nothing written: {str(exc)[:300]}")

    _write_atomic(clean, stage_paths(data, month)["clean"])
    _write_atomic(rejects, stage_paths(data, month)["rejects"])

    rec.rows_corrected = int(prepared.filter(pl.col("correction_code").is_not_null()).height)
    rec.reasons = {r: n for r, n in
                   rejects.group_by("reason_code").len().sort("reason_code").iter_rows()}
    rec.warnings = _modal_time_warning(prepared)
    rec.status = "LOADED"
    rec.seconds = round(time.perf_counter() - t0, 3)
    runlog.append(log, rec)
    return rec
