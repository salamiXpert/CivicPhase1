"""Run log (R3): one JSON line per load attempt. Counts and codes only, never row contents."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import polars as pl


@dataclass
class RunRecord:
    run_id: str
    started_at_utc: str
    file: str
    file_sha256: str
    month: str
    status: str                       # LOADED or FAILED
    rows_read: int = 0
    rows_loaded: int = 0
    rows_set_aside: int = 0
    rows_corrected: int = 0
    balanced: bool = False            # rows_read == rows_loaded + rows_set_aside (R6)
    reasons: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    error: str = ""
    seconds: float = 0.0
    pipeline_version: str = ""


def append(log_path: Path, rec: RunRecord) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(rec), sort_keys=True) + "\n")


def read(log_path: Path) -> list[dict]:
    if not log_path.exists():
        return []
    return [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line]


def latest_per_month(log_path: Path) -> list[dict]:
    """The most recent LOADED run for each month (a reload supersedes the earlier run)."""
    latest: dict[str, dict] = {}
    for r in read(log_path):
        if r["status"] == "LOADED":
            latest[r["month"]] = r
    return [latest[m] for m in sorted(latest)]


def to_frame(records: list[dict]) -> pl.DataFrame:
    rows = [{**{k: v for k, v in r.items() if k not in ("reasons", "warnings")},
             "reasons": json.dumps(r["reasons"], sort_keys=True), "warnings": "; ".join(r["warnings"])}
            for r in records]
    return pl.DataFrame(rows)
