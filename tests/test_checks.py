"""R4, R5: every validation rule has a test. A failing row is set aside with a reason code,
never dropped and never silently corrected."""
import polars as pl
import pytest

from civicpulse import checks
from conftest import d, row


def only_reason(env, rows, comp_no):
    env.load("2026-03", rows)
    return env.reasons("2026-03").get(comp_no)


CASES = [
    ("MISSING_COMP_NO", row("", d(2))),
    ("BAD_REG_DT", row("X", "not a date")),
    ("BAD_CLOSE_DT", row("X", d(2), "31-31-2026 10:00", status="CLOSED")),
    ("TEST_ROW", row("X", d(2), typ="TEST")),
    ("UNKNOWN_CATEGORY", row("X", d(2), typ="WIDGET")),
    ("UNKNOWN_STATUS", row("X", d(2), status="PENDING")),
    ("UNKNOWN_ZONE", row("X", d(2), zone="ZONE 99")),
    ("CLOSE_BEFORE_REG", row("X", d(3, "10:00"), d(3, "08:00"))),
    ("CLOSED_WITHOUT_CLOSE_DT", row("X", d(2), "", status="CLOSED")),
    ("OPEN_WITH_CLOSE_DT", row("X", d(2), d(3), status="OPEN")),
    ("REG_OUTSIDE_FILE_MONTH", row("X", d(2, month=4))),
]


@pytest.mark.parametrize("code,bad_row", CASES)
def test_each_rule_sets_the_row_aside_with_its_reason_code(env, code, bad_row):
    good = row("OK", d(2), d(2, "17:00"))
    env.load("2026-03", [good, bad_row])
    assert env.reasons("2026-03") == {bad_row[0]: code}
    assert env.clean("2026-03")["complaint_id"].to_list() == ["OK"]
    assert code in checks.REASONS


def test_every_reason_code_has_a_test():
    # DUPLICATE_COMP_NO has its own tests below (it needs two rows)
    assert {c for c, _ in CASES} | {"DUPLICATE_COMP_NO"} == set(checks.REASONS)


def test_duplicate_complaint_logged_through_two_channels_is_one_complaint(env):
    env.load("2026-03", [row("D1", d(2), source="APP"), row("D1", d(2), source="PHONE"), row("D1", d(2), source="APP")])
    c, r = env.clean("2026-03"), env.rejects("2026-03")
    assert c.height == 1 and c["channels"][0] == "APP|PHONE"
    assert r.height == 2 and set(r["reason_code"]) == {"DUPLICATE_COMP_NO"}


def test_a_test_row_sharing_a_number_with_a_real_complaint_does_not_displace_it(env):
    env.load("2026-03", [row("S1", d(2), typ="TEST"), row("S1", d(2), typ="NO WATER")])
    assert env.clean("2026-03")["category"].to_list() == ["NO WATER"]
    assert env.rejects("2026-03")["reason_code"].to_list() == ["TEST_ROW"]


def test_rejected_row_keeps_everything_needed_to_find_it_again(env):
    env.load("2026-03", [row("X", d(2), "31-31-2026 10:00", status="CLOSED")])
    r = env.rejects("2026-03").row(0, named=True)
    assert r["raw_row_no"] == 2 and r["close_dt_raw"] == "31-31-2026 10:00" and r["source_file"].endswith("03.csv")


def test_all_failing_checks_are_listed_not_just_the_first(env):
    env.load("2026-03", [row("X", d(3, "10:00"), d(3, "08:00"), zone="ZONE 99")])
    r = env.rejects("2026-03").row(0, named=True)
    assert r["reason_code"] == "UNKNOWN_ZONE" and r["all_reasons"] == "UNKNOWN_ZONE|CLOSE_BEFORE_REG"


def test_three_date_formats_give_the_same_instant(env):
    env.load("2026-03", [row("A", "14-03-2026 17:14"), row("B", "14/03/26 05:14 PM"),
                         row("C", "2026-03-14T17:14:00")])
    assert env.clean("2026-03")["reg_ts"].n_unique() == 1


def test_morning_and_afternoon_times_in_12_hour_format(env):
    env.load("2026-03", [row("A", "14/03/26 09:00 AM"), row("B", "14/03/26 12:30 PM")])
    ts = dict(zip(*env.clean("2026-03").select("complaint_id", "reg_ts").to_dict(as_series=False).values()))
    assert ts["A"].hour == 9 and (ts["B"].hour, ts["B"].minute) == (12, 30)


def test_spelling_variants_are_normalised_and_the_raw_value_is_kept(env):
    env.load("2026-03", [
        row("A", d(2), d(2, "15:00"), typ="Leakage - Main Line", zone="Z-04", status="closed", loc="freeganj"),
        row("B", d(2), typ="No supply", zone="ZONE-4", status="Open", loc="Freeganj"),
        row("C", d(2), typ="LOW PR.", zone="Zone 10", loc="Nana kheda"),
        row("D", d(2), typ="Chamber overflow", zone="ZONE 7B", loc="Nanakheda"),
    ])
    c = env.clean("2026-03").sort("complaint_id")
    assert c["category"].to_list() == ["LEAKAGE", "NO WATER", "LOW PRESSURE", "SEWER OVERFLOW"]
    assert c["zone"].to_list() == ["ZONE 4", "ZONE 4", "ZONE 10", "ZONE 7B"]
    assert c["status"].to_list() == ["CLOSED", "OPEN", "OPEN", "OPEN"]
    assert c["locality"].to_list() == ["Freeganj", "Freeganj", "Nanakheda", "Nanakheda"]
    assert c["comp_type_raw"][0] == "Leakage - Main Line" and c["zone_raw"][0] == "Z-04"


def test_blank_zone_is_unallocated_not_dropped(env):          # business rule 5
    env.load("2026-03", [row("A", d(2), zone="")])
    assert env.clean("2026-03")["zone"].to_list() == ["UNALLOCATED"]


def test_coded_correction_is_applied_flagged_and_counted(env):
    env.set_corrections("file_month,shift_minutes,correction_code,reason\n2026-03,330,TZ_SHIFT_UTC_TO_IST,test\n")
    rec = env.load("2026-03", [row("A", "14-03-2026 03:30", "14-03-2026 05:30", status="CLOSED")])
    c = env.clean("2026-03").row(0, named=True)
    assert (c["reg_ts"].hour, c["reg_ts"].minute) == (9, 0) and c["close_ts"].hour == 11
    assert c["correction_code"] == "TZ_SHIFT_UTC_TO_IST" and rec.rows_corrected == 1


def test_uncorrected_rows_carry_no_correction_flag(env):
    env.load("2026-03", [row("A", d(2))])
    assert env.clean("2026-03")["correction_code"].to_list() == [None]


def test_file_on_a_different_clock_raises_a_warning(env):
    rows = [row(f"A{i}", d(1 + i % 28, "03:30")) for i in range(300)]
    rec = env.load("2026-03", rows)
    assert any("MODAL_REG_TIME_03:30" in w for w in rec.warnings)
    assert env.load("2026-03", [row(f"B{i}", d(1 + i % 28, "09:00")) for i in range(300)]).warnings == []


def test_pandera_contract_rejects_a_bad_clean_frame():
    """The safety net: a kept row that closes before it opens must fail the contract."""
    from datetime import datetime

    from civicpulse.contract import clean_schema
    frame = pl.DataFrame({"complaint_id": ["A"], "reg_ts": [datetime(2026, 3, 2, 10)],
                          "close_ts": [datetime(2026, 3, 2, 9)], "category": ["LEAKAGE"],
                          "status": ["CLOSED"], "zone": ["ZONE 1"], "locality": ["X"], "channels": ["APP"],
                          "file_month": ["2026-03"], "raw_row_no": [2]})
    with pytest.raises(Exception):
        clean_schema(["LEAKAGE"]).validate(frame)
    good = frame.with_columns(close_ts=pl.lit(datetime(2026, 3, 2, 11)))
    clean_schema(["LEAKAGE"]).validate(good)
