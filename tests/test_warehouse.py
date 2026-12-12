"""R8, R9: dimensions, fact table and the daily table; time allowed (working hours, 24x7)."""
import datetime as dt

import pytest

from conftest import d, row
from civicpulse import warehouse


def fact(env, rows, as_of="2026-03-31 23:59:59", month="2026-03", holidays=None):
    if holidays is not None:
        env.set_holidays(holidays)
    env.load(month, rows)
    env.build(as_of)
    cols = "complaint_id, elapsed_clock_hours, hours_to_close, outcome, is_closed, in_measures"
    return {r[0]: r for r in env.q(f"select {cols} from fact_complaint")}


def test_march_2026_calendar_is_what_the_tests_assume():
    assert dt.date(2026, 3, 13).weekday() == 4 and dt.date(2026, 3, 14).weekday() == 5   # Fri, Sat
    assert dt.date(2026, 3, 15).weekday() == 6 and dt.date(2026, 3, 16).weekday() == 0   # Sun, Mon


def test_working_hours_across_a_friday_evening_and_saturday_morning(env):
    f = fact(env, [row("A", d(13, "16:30"), d(14, "11:00"))])
    assert f["A"][1] == pytest.approx(2.0)          # 16:30-17:30 Fri + 10:00-11:00 Sat


def test_sunday_is_not_working_time(env):
    f = fact(env, [row("A", d(14, "17:00"), d(16, "10:30"))])
    assert f["A"][1] == pytest.approx(1.0)          # 0.5 Sat + 0.5 Mon
    f = fact(env, [row("B", d(15, "12:00"), d(16, "11:00"))])
    assert f["B"][1] == pytest.approx(1.0)          # registered on a Sunday


def test_a_public_holiday_is_not_working_time(env):
    rows = [row("A", d(14, "17:00"), d(17, "10:30"))]
    assert fact(env, rows)["A"][1] == pytest.approx(8.5)                  # 0.5 + 7.5 (Mon) + 0.5
    assert fact(env, rows, holidays=["2026-03-16"])["A"][1] == pytest.approx(1.0)


def test_hours_before_opening_and_after_closing_do_not_count(env):
    f = fact(env, [row("A", d(9, "06:00"), d(9, "09:59"))])
    assert f["A"][1] == pytest.approx(0.0) and f["A"][2] == pytest.approx(3 + 59 / 60)


def test_24x7_clock_counts_every_hour_including_nights_and_sundays(env):
    f = fact(env, [row("A", d(14, "23:00"), d(15, "11:00"), typ="NO WATER")])
    assert f["A"][1] == pytest.approx(12.0)


def test_time_allowed_boundary_leakage_24_working_hours(env):
    # Mon 9 March 10:00 + 7.5 + 7.5 + 7.5 working hours = Thu 12 March 10:00 + ... 24.0h exactly at 11:30
    f = fact(env, [row("IN", d(9, "10:00"), d(12, "11:30")), row("OUT", d(9, "10:00"), d(12, "11:31"))])
    assert f["IN"][3] == "WITHIN_TIME" and f["OUT"][3] == "LATE"
    assert f["IN"][1] == pytest.approx(24.0)


def test_time_allowed_boundary_no_water_12_clock_hours(env):
    f = fact(env, [row("IN", d(13, "08:00"), d(13, "20:00"), typ="NO WATER"),
                   row("OUT", d(13, "08:00"), d(13, "20:01"), typ="NO WATER")])
    assert f["IN"][3] == "WITHIN_TIME" and f["OUT"][3] == "LATE"


def test_open_complaints_are_overdue_or_not_yet_due_at_as_of(env):
    f = fact(env, [row("OLD", d(9, "10:00")), row("NEW", d(19, "10:00"))], as_of="2026-03-20 12:00:00")
    assert f["OLD"][3] == "OPEN_OVERDUE" and f["NEW"][3] == "OPEN_NOT_DUE"
    assert f["NEW"][1] == pytest.approx(9.5)        # Thu 7.5 + Fri 10:00-12:00


def test_categories_without_a_target_are_marked_no_target(env):
    f = fact(env, [row("T", d(2), d(3), typ="TANKER REQUEST")])
    assert f["T"][3] == "NO_TARGET" and f["T"][4] is True


def test_billing_is_loaded_but_excluded_from_every_measure(env):
    env.load("2026-03", [row("B", d(2), d(3), typ="BILLING"), row("L", d(2), d(2, "12:00"))])
    env.build()
    assert env.q("select count(*) from fact_complaint")[0][0] == 2
    assert env.q("select count(*) from fact_complaint where in_measures")[0][0] == 1
    assert env.q("select registered from m_cohort where reg_month='ALL' and category='ALL' and zone='ALL'")[0][0] == 1
    assert env.q("select sum(opened) from agg_daily")[0][0] == 1
    assert env.q("select count(*) from m_cohort where category='BILLING'")[0][0] == 0


def test_dimensions(env):
    env.load("2026-03", [row("A", d(2), zone="ZONE 7A"), row("B", d(2), zone="ZONE 7B"), row("C", d(2), zone="")])
    env.build()
    z = dict(env.q("select zone, zone_reporting from dim_zone"))
    assert z["ZONE 7A"] == "ZONE 7" and z["ZONE 7B"] == "ZONE 7" and z["UNALLOCATED"] == "UNALLOCATED"
    cat = {r[0]: r[1:] for r in env.q("select category, allowed_hours, clock, has_target, is_billing from dim_category")}
    assert cat["LEAKAGE"] == (24.0, "WORKING", True, False) and cat["NO WATER"] == (12.0, "24X7", True, False)
    cal = env.q("select min(cal_date), max(cal_date), count(*) from dim_calendar")[0]
    assert (cal[0], cal[1], cal[2]) == (dt.date(2026, 3, 2), dt.date(2026, 3, 31), 30)
    sun = env.q("select is_working_day from dim_calendar where cal_date = DATE '2026-03-15'")[0][0]
    assert sun is False


def test_agg_daily_opened_closed_and_running_open_total(env):
    env.load("2026-03", [
        row("A", d(2, "09:00"), d(2, "17:00")),      # opened and closed on the 2nd
        row("B", d(2, "10:00"), d(4, "10:00")),      # open at end of 2nd and 3rd, closed on the 4th
        row("C", d(3, "10:00")),                     # still open
    ])
    env.build("2026-03-06 12:00:00")
    q = env.q("""select cal_date, sum(opened), sum(closed), sum(open_eod) from agg_daily
                 group by 1 order by 1""")
    got = {r[0].day: r[1:] for r in q}
    assert got[2] == (2, 1, 1) and got[3] == (1, 0, 2) and got[4] == (0, 1, 1) and got[6] == (0, 0, 1)


def test_open_end_of_day_identity_holds_on_every_day(env):
    """open_eod(day) = open_eod(day-1) + opened - closed, and equals the count of complaints that
    are registered on or before the day and not closed on or before it."""
    rows = [row(f"C{i}", d(1 + i % 20, "11:00"), d(1 + i % 20 + (i % 4), "15:00") if i % 3 else "")
            for i in range(60)]
    env.load("2026-03", rows)
    env.build("2026-03-31 12:00:00")
    assert env.q("""
        with a as (select cal_date, sum(open_eod) n from agg_daily group by 1),
             b as (select cal_date, count(*) n from v_open_complaint_day group by 1)
        select count(*) from a left join b using (cal_date) where a.n <> coalesce(b.n, 0)""")[0][0] == 0
    assert env.q("""
        select count(*) from (select cal_date, sum(open_eod) n from agg_daily group by 1) a
        where a.n <> (select count(*) from fact_complaint f where f.in_measures and f.reg_date <= a.cal_date
                      and (f.close_date is null or f.close_date > a.cal_date))""")[0][0] == 0


def test_every_complaint_appears_once_in_the_fact_table(env):
    env.load("2026-03", [row(f"C{i}", d(2 + i % 5)) for i in range(40)])
    env.build()
    assert env.q("select count(*), count(distinct complaint_id) from fact_complaint")[0] == (40, 40)


def test_a_complaint_number_in_two_months_stops_the_build(env):
    env.load("2026-03", [row("DUP", d(2))])
    env.load("2026-04", [row("DUP", d(2, month=4))])
    with pytest.raises(warehouse.BuildError, match="more than one month"):
        env.build("2026-04-30 12:00:00")


def test_build_without_any_loaded_month_is_refused(env):
    with pytest.raises(warehouse.BuildError, match="no loaded months"):
        env.build()


def test_unusable_targets_file_stops_the_build(env):
    env.load("2026-03", [row("A", d(2))])
    (env.raw / "targets.csv").write_text("COMP_TYPE,TIME_ALLOWED_HRS,CLOCK\nLEAKAGE,24,SOMETIMES\n")
    with pytest.raises(warehouse.BuildError, match="targets file"):
        env.build()
