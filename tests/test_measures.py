"""R10-R14: volume, time to close (median, p90), backlog and share within time allowed.
Each measure is defined once in measures.py; these tests pin its meaning on small known data."""
import pytest

from civicpulse import measures
from conftest import d, row


def nowater(i: int, hours: int, **kw):
    """A NO WATER complaint registered at 08:00 on day i and closed `hours` later."""
    from datetime import datetime, timedelta
    reg = datetime(2026, 3, i, 8, 0)
    c = (reg + timedelta(hours=hours)).strftime("%d-%m-%Y %H:%M")
    return row(f"N{i}-{hours}", reg.strftime("%d-%m-%Y %H:%M"), c, typ="NO WATER", **kw)


@pytest.fixture
def ten(env):
    env.load("2026-03", [nowater(2 + i, 2 * (i + 1)) for i in range(10)])   # 2,4,...,20 hours
    env.build("2026-03-31 23:59:59")
    return env


def one(env, col, month="ALL", cat="ALL", zone="ALL"):
    return env.q(f"select {col} from m_cohort where reg_month='{month}' and category='{cat}' and zone='{zone}'")[0][0]


def test_r11_volume_registered_closed_open(env):
    env.load("2026-03", [row("A", d(2), d(3)), row("B", d(2)), row("C", d(4), d(4, "15:00"))])
    env.build()
    assert (one(env, "registered"), one(env, "closed"), one(env, "open")) == (3, 2, 1)


def test_r12_time_to_close_median_and_p90_in_hours(ten):
    assert one(ten, "ttc_median_h") == pytest.approx(11.0)
    assert one(ten, "ttc_p90_h") == pytest.approx(18.2)       # linear interpolation, position 0.9*(10-1)


def test_r12_time_to_close_ignores_open_complaints(env):
    env.load("2026-03", [nowater(2, 4), nowater(3, 8), row("OPEN", d(4), typ="NO WATER")])
    env.build()
    assert one(env, "ttc_median_h") == pytest.approx(6.0) and one(env, "registered") == 3


def test_r13_share_within_time_allowed(ten):                  # NO WATER allows 12 clock hours
    assert one(ten, "within_time") == 6 and one(ten, "late") == 4
    assert one(ten, "pct_within_time") == pytest.approx(60.0)


def test_r13_still_open_complaints_do_not_count_as_within_time(env):
    env.load("2026-03", [nowater(2, 4), row("O1", d(2), typ="NO WATER"), row("O2", d(30, "09:00"), typ="NO WATER")])
    env.build("2026-03-30 10:00:00")                          # O1 overdue, O2 still inside 12h
    assert one(env, "open_overdue") == 1 and one(env, "open_not_due") == 1
    assert one(env, "pct_within_time") == pytest.approx(100 / 3)


def test_r13_categories_with_no_time_allowed_are_left_out_of_the_percentage(env):
    env.load("2026-03", [nowater(2, 4), row("T", d(2), d(3), typ="TANKER REQUEST")])
    env.build()
    assert one(env, "no_target") == 1 and one(env, "pct_within_time") == pytest.approx(100.0)


def test_cuts_roll_up_to_all_and_add_up(env):
    env.load("2026-03", [row("A", d(2), d(3), zone="ZONE 1"), row("B", d(3), d(4), zone="ZONE 2", typ="NO WATER"),
                         row("C", d(4), zone="ZONE 2")])
    env.load("2026-04", [row("D", d(2, month=4), d(3, month=4), zone="ZONE 1")])
    env.build("2026-04-30 12:00:00")
    assert one(env, "registered") == 4
    assert one(env, "registered", month="2026-03") == 3
    assert one(env, "registered", zone="ZONE 2") == 2
    assert one(env, "registered", cat="NO WATER", zone="ZONE 2", month="2026-03") == 1
    by_zone = env.q("select sum(registered) from m_cohort where reg_month='ALL' and category='ALL' and zone<>'ALL'")[0][0]
    assert by_zone == 4


def test_zone_7a_and_7b_roll_up_to_zone_7_by_default(env):
    import duckdb
    env.load("2026-03", [row("A", d(2), zone="ZONE 7A"), row("B", d(2), zone="ZONE 7B"), row("C", d(2), zone="ZONE 7")])
    env.build()
    assert one(env, "registered", zone="ZONE 7") == 3
    assert env.q("select count(*) from m_cohort where zone in ('ZONE 7A','ZONE 7B')")[0][0] == 0
    con = duckdb.connect(str(env.data / "warehouse.duckdb"), read_only=True)
    recorded = con.execute(measures.measure_sql("cohort", ["zone"], zone_level="recorded")).fetchall()
    assert {r[0]: r[1] for r in recorded} == {"ZONE 7": 1, "ZONE 7A": 1, "ZONE 7B": 1}


def test_r14_backlog_and_its_age(env):
    env.load("2026-03", [row("OLD", d(2, "09:00"), typ="LEAKAGE")])
    env.build("2026-03-10 12:00:00")
    rows = {r[0].day: r[1:] for r in env.q(
        "select date, open_eod, round(median_age_h, 1), open_lt_1d, open_1_3d, open_7_30d "
        "from m_backlog_daily where category='ALL' and zone='ALL'")}
    assert rows[2] == (1, 15.0, 1, 0, 0)          # 09:00 to midnight
    assert rows[3] == (1, 39.0, 0, 1, 0)
    assert rows[10] == (1, 195.0, 0, 0, 1)        # capped at as_of 12:00 on the 10th


def test_r14_backlog_drops_when_the_complaint_closes(env):
    env.load("2026-03", [row("A", d(2, "09:00"), d(4, "10:00"))])
    env.build("2026-03-10 12:00:00")
    by_day = {r[0].day: r[1] for r in env.q("select date, open_eod from m_backlog_daily where category='ALL' and zone='ALL'")}
    assert by_day == {2: 1, 3: 1}                 # open at end of 2nd and 3rd; closed on the 4th
    assert {r[0].day: r[1] for r in env.q("select date, open_eod from m_flow_daily where category='ALL' and zone='ALL'")}[4] == 0


def test_r10_each_measure_is_defined_once_and_the_tables_use_exactly_those_definitions(ten):
    for ms in measures.SETS.values():
        cols = [r[0] for r in ten.q(f"select column_name from information_schema.columns where table_name='{ms.table}'")]
        assert set(ms.measures) <= set(cols)
        assert set(cols) == set(ms.measures) | set(ms.fixed) | set(ms.cube)
    # the query printed for the client is the one the table was built from
    sql = measures.measure_sql("cohort", ["reg_month", "category"])
    assert "quantile_cont(hours_to_close, 0.9) AS ttc_p90_h" in sql and "GROUP BY reg_month, category" in sql


def test_an_unknown_dimension_is_refused():
    with pytest.raises(ValueError, match="unknown dimension"):
        measures.measure_sql("cohort", ["colour"])


def test_a_live_query_over_the_same_definitions_gives_the_same_number(ten):
    import duckdb
    con = duckdb.connect(str(ten.data / "warehouse.duckdb"), read_only=True)
    cur = con.execute(measures.measure_sql("cohort", ["reg_month"]))
    cols = [c[0] for c in cur.description]
    live = dict(zip(cols, cur.fetchall()[0]))
    assert live["reg_month"] == "2026-03" and live["registered"] == 10
    assert live["ttc_median_h"] == pytest.approx(one(ten, "ttc_median_h", month="2026-03"))
