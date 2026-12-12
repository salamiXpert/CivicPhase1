"""R1 (load one month at a time, any order), R2 (no duplicates on reload), R3 (run log), R6."""
import json

import polars as pl

from conftest import FAKE_NAME, FAKE_PHONE, d, row


def month_rows(prefix: str, month: int, n: int = 5):
    return [row(f"{prefix}{i}", d(1 + i, "11:00", month), d(1 + i, "15:00", month)) for i in range(n)]


def test_r6_rows_read_equals_loaded_plus_set_aside(env):
    rows = month_rows("A", 3) + [row("T1", d(2), typ="TEST"), row("", d(3))]
    rec = env.load("2026-03", rows)
    assert rec.status == "LOADED"
    assert rec.rows_read == 7 and rec.rows_loaded == 5 and rec.rows_set_aside == 2
    assert rec.balanced and rec.rows_read == rec.rows_loaded + rec.rows_set_aside
    assert env.clean("2026-03").height + env.rejects("2026-03").height == 7


def test_r2_loading_a_month_twice_changes_nothing(env):
    rows = month_rows("A", 3) + [row("A0", d(1, "11:00"), source="PHONE")]
    env.load("2026-03", rows)
    first = (env.clean("2026-03"), env.rejects("2026-03"))
    env.load("2026-03", rows)
    assert env.clean("2026-03").equals(first[0]) and env.rejects("2026-03").equals(first[1])
    assert len(list((env.data / "stage" / "clean").glob("*.parquet"))) == 1
    assert env.clean("2026-03")["complaint_id"].is_unique().all()


def test_r2_reload_after_file_is_corrected_replaces_the_month(env):
    env.load("2026-03", month_rows("A", 3, 5))
    env.load("2026-03", month_rows("A", 3, 3))   # corrected file now has 3 rows
    assert env.clean("2026-03").height == 3


def test_r1_any_order_gives_the_same_result(env, tmp_path, monkeypatch):
    mar, apr = month_rows("M", 3), month_rows("P", 4)
    env.load("2026-03", mar); env.load("2026-04", apr)
    a = {m: env.clean(m) for m in ("2026-03", "2026-04")}
    monkeypatch.setenv("CIVICPULSE_DATA", str(tmp_path / "data2"))
    from civicpulse import load
    load.load_month(env.write("2026-04", apr), tmp_path / "data2")
    load.load_month(env.write("2026-03", mar), tmp_path / "data2")
    for m in a:
        assert pl.read_parquet(tmp_path / "data2" / "stage" / "clean" / f"month={m}.parquet").equals(a[m])


def test_r3_run_log_has_file_rows_and_time(env):
    env.load("2026-03", month_rows("A", 3) + [row("T1", d(2), typ="TEST")])
    env.load("2026-03", month_rows("A", 3))
    lines = (env.data / "stage" / "run_log.jsonl").read_text().splitlines()
    assert len(lines) == 2                                  # every load is logged, repeats included
    r = json.loads(lines[0])
    for key in ("file", "file_sha256", "rows_read", "rows_loaded", "rows_set_aside", "seconds",
                "started_at_utc", "status", "reasons", "balanced"):
        assert key in r
    assert r["file"] == "KJSL_complaints_2026_03.csv" and r["reasons"] == {"TEST_ROW": 1}
    assert r["seconds"] >= 0


def test_failed_load_is_logged_and_leaves_earlier_data_alone(env):
    env.load("2026-03", month_rows("A", 3))
    before = env.clean("2026-03")
    bad_header = [h for h in ("COMP_NO", "REG_DT")]
    rec = env.load("2026-03", [["X", "Y"]], header=bad_header)
    assert rec.status == "FAILED" and "missing columns" in rec.error
    assert env.clean("2026-03").equals(before)
    assert json.loads((env.data / "stage" / "run_log.jsonl").read_text().splitlines()[-1])["status"] == "FAILED"


def test_bad_file_name_is_refused(env):
    from civicpulse import load
    p = env.raw / "complaints_march.csv"
    p.write_text("COMP_NO\n1\n")
    rec = load.load_month(p, env.data)
    assert rec.status == "FAILED" and "file name" in rec.error


def test_no_personal_data_anywhere_outside_the_raw_file(env):
    """Acceptance 7: no name or phone number in any output, log or reject file."""
    env.load("2026-03", month_rows("A", 3) + [row("T1", d(2), typ="TEST"), row("A1", d(2))])
    env.build()
    for f in list(env.data.rglob("*")):
        if f.suffix == ".parquet":
            df = pl.read_parquet(f)
            assert "CONSUMER" not in df.columns and "MOBILE" not in df.columns
            for c in df.select(pl.col(pl.String)).columns:
                s = df[c].fill_null("")
                assert not s.str.contains(FAKE_NAME[:8]).any() and not s.str.contains(FAKE_PHONE).any()
        elif f.is_file() and f.suffix in (".jsonl", ".csv"):
            text = f.read_text()
            assert FAKE_NAME not in text and FAKE_PHONE not in text
    import duckdb
    con = duckdb.connect(str(env.data / "warehouse.duckdb"), read_only=True)
    cols = {r[0] for r in con.execute("select column_name from information_schema.columns").fetchall()}
    assert not {"consumer", "mobile"} & {c.lower() for c in cols}
