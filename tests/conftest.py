"""Shared helpers. All test data is synthetic: fake names and phone numbers, never client data."""
from __future__ import annotations

import csv
import shutil
from dataclasses import dataclass
from pathlib import Path

import polars as pl
import pytest

from civicpulse import load, warehouse
from civicpulse.config import ROOT

HEADER = ["COMP_NO", "REG_DT", "CLOSE_DT", "COMP_TYPE", "ZONE", "STATUS", "SOURCE",
          "CONSUMER", "MOBILE", "LOCALITY", "RESOLVED_DT"]
FAKE_NAME, FAKE_PHONE = "Fakename Q.", "9000000001"
TARGETS = ("COMP_TYPE,TIME_ALLOWED_HRS,CLOCK\r\nLEAKAGE,24,WORKING\r\nNO WATER,12,24X7\r\n"
           "LOW PRESSURE,48,WORKING\r\nSEWER OVERFLOW,8,24X7\r\n")


def row(no, reg, close="", typ="LEAKAGE", zone="ZONE 1", status=None, source="APP",
        loc="Rishi Nagar", resolved=""):
    status = status or ("CLOSED" if close else "OPEN")
    return [no, reg, close, typ, zone, status, source, FAKE_NAME, FAKE_PHONE, loc, resolved]


def d(day: int, hm: str = "09:00", month: int = 3) -> str:
    """A register-style timestamp in March 2026 by default (14 March 2026 is a Saturday)."""
    return f"{day:02d}-{month:02d}-2026 {hm}"


@dataclass
class Env:
    root: Path
    data: Path
    raw: Path
    config: Path

    def write(self, month: str, rows: list[list[str]], header=None) -> Path:
        p = self.raw / f"KJSL_complaints_{month.replace('-', '_')}.csv"
        with p.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\r\n")
            w.writerow(header or HEADER)
            w.writerows(rows)
        return p

    def load(self, month: str, rows: list[list[str]], header=None):
        return load.load_month(self.write(month, rows, header), self.data)

    def clean(self, month: str) -> pl.DataFrame:
        return pl.read_parquet(self.data / "stage" / "clean" / f"month={month}.parquet")

    def rejects(self, month: str) -> pl.DataFrame:
        return pl.read_parquet(self.data / "stage" / "rejects" / f"month={month}.parquet")

    def reasons(self, month: str) -> dict[str, str]:
        r = self.rejects(month)
        return dict(zip(r["comp_no"], r["reason_code"]))

    def build(self, as_of: str = "2026-03-31 23:59:59"):
        return warehouse.build(self.data, as_of=as_of, targets=self.raw / "targets.csv")

    def q(self, sql: str):
        import duckdb
        con = duckdb.connect(str(self.data / "warehouse.duckdb"), read_only=True)
        try:
            return con.execute(sql).fetchall()
        finally:
            con.close()

    def set_corrections(self, text: str):
        (self.config / "corrections.csv").write_text(text, encoding="utf-8", newline="")

    def set_holidays(self, dates: list[str]):
        (self.config / "holidays.csv").write_text(
            "holiday_date,name\n" + "".join(f"{x},Test holiday\n" for x in dates),
            encoding="utf-8",
            newline="",
        )


@pytest.fixture
def env(tmp_path, monkeypatch) -> Env:
    cfg = tmp_path / "config"
    shutil.copytree(ROOT / "config", cfg)
    (cfg / "corrections.csv").write_text(
        "file_month,shift_minutes,correction_code,reason\n",
        encoding="utf-8",
        newline="",
    )
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "targets.csv").write_text(TARGETS, encoding="utf-8", newline="")
    monkeypatch.setenv("CIVICPULSE_CONFIG", str(cfg))
    monkeypatch.setenv("CIVICPULSE_DATA", str(tmp_path / "data"))
    return Env(tmp_path, tmp_path / "data", raw, cfg)
