"""End to end: the one-command rebuild (acceptance 8), and the client's real files when present."""
import os
from pathlib import Path

import polars as pl
import pytest

from civicpulse import cli
from civicpulse.config import ROOT, TARGETS_FILENAME
from conftest import TARGETS, d, row


def test_rebuild_from_raw_files_with_one_command_is_repeatable(env, capsys):
    env.write("2026-03", [row("A", d(2), d(3)), row("B", d(3), typ="TEST"), row("A", d(2), d(3), source="PHONE")])
    env.write("2026-04", [row("C", d(2, month=4), d(3, month=4)), row("D", d(5, month=4))])
    (env.raw / TARGETS_FILENAME).write_text(TARGETS, encoding="utf-8", newline="")
    args = ["rebuild", "--raw", str(env.raw), "--as-of", "2026-04-30 12:00:00", "--expect-total", "5"]
    assert cli.main(args) == 0
    first = pl.read_parquet(env.data / "marts" / "m_cohort.parquet")
    assert cli.main(args) == 0
    assert first.equals(pl.read_parquet(env.data / "marts" / "m_cohort.parquet"))
    out = capsys.readouterr().out
    assert "total rows read: 5" in out and "MISMATCH" not in out


def test_rebuild_fails_loudly_when_the_expected_total_is_wrong(env):
    env.write("2026-03", [row("A", d(2), d(3))])
    (env.raw / TARGETS_FILENAME).write_text(TARGETS, encoding="utf-8", newline="")
    assert cli.main(["rebuild", "--raw", str(env.raw), "--expect-total", "99"]) == 1


def test_measure_sql_command_prints_the_query(env, capsys):
    assert cli.main(["measures", "--set", "cohort", "--by", "reg_month,category", "--sql"]) == 0
    assert "FROM fact_complaint" in capsys.readouterr().out


REAL = Path(os.environ.get("CIVICPULSE_REAL_RAW", ROOT / "data" / "raw"))
needs_real = pytest.mark.skipif(len(list(REAL.glob("KJSL_complaints_20*.csv"))) != 12,
                                reason="client files not present (they stay out of the repository)")


@needs_real
def test_real_files_acceptance_1_and_2_and_7(tmp_path, monkeypatch):
    monkeypatch.setenv("CIVICPULSE_DATA", str(tmp_path))
    assert cli.main(["rebuild", "--raw", str(REAL), "--expect-total", "31845"]) == 0   # acceptance 1 and 8
    log = [__import__("json").loads(x) for x in (tmp_path / "stage" / "run_log.jsonl").read_text().splitlines()]
    assert sum(r["rows_read"] for r in log) == 31845
    assert all(r["rows_read"] == r["rows_loaded"] + r["rows_set_aside"] for r in log)
    assert sum(r["rows_loaded"] for r in log) == 30602 and sum(r["rows_set_aside"] for r in log) == 1243
    assert [r["rows_corrected"] for r in log if r["month"] == "2026-09"] == [3484]
    assert not any(r["warnings"] for r in log)
    before = pl.read_parquet(tmp_path / "stage" / "clean" / "month=2026-04.parquet")
    cli.main(["load", str(REAL / "KJSL_complaints_2026_04.csv")])                       # acceptance 2
    assert before.equals(pl.read_parquet(tmp_path / "stage" / "clean" / "month=2026-04.parquet"))
    for f in tmp_path.rglob("*.parquet"):                                                 # acceptance 7
        cols = pl.read_parquet(f).columns
        assert "CONSUMER" not in cols and "MOBILE" not in cols
