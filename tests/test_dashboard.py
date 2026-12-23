"""R25-R28: the dashboard filters work, the ranked table and trends render, every figure comes from
the shared measure definitions and can be reproduced by the query shown."""
from datetime import date

import duckdb
import pytest
from streamlit.testing.v1 import AppTest

from civicpulse import dash_data as dd
from civicpulse import measures
from civicpulse.config import ROOT
from conftest import d, row

APP = str(ROOT / "src" / "civicpulse" / "dashboard.py")


@pytest.fixture
def built(env):
    rows = [row(f"A{i}", d(2 + i % 20, "11:00"), d(2 + i % 20, "15:00"), zone=f"ZONE {1 + i % 3}") for i in range(30)]
    rows += [row(f"N{i}", d(3 + i % 10, "08:00"), d(3 + i % 10, "08:00").replace("08:00", "22:00"),
                 typ="NO WATER", zone="ZONE 2") for i in range(10)]
    rows += [row("OPEN1", d(5), zone="ZONE 3"), row("BILL", d(5), d(6), typ="BILLING")]
    env.load("2026-03", rows)
    env.build("2026-03-31 12:00:00")
    return env


def run_app(env):
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    return at


def test_dashboard_renders_with_every_filter_and_section(built):
    at = run_app(built)
    assert not at.exception
    assert at.title[0].value == "Complaint service performance"
    assert {w.key for w in at.multiselect} == {"categories", "zones"} and at.date_input[0].key == "date_range"
    assert [m.label for m in at.metric][:4] == ["Complaints registered", "Closed within time allowed",
                                                "Median time to close", "90th percentile time to close"]
    assert len(at.table) == 1 and len(at.get("vega_lite_chart")) >= 3
    assert [h.value for h in at.header][0].startswith("Which zones")


def test_headline_figures_equal_the_shared_measures(built):
    at = run_app(built)
    con = duckdb.connect(str(built.data / "warehouse.duckdb"), read_only=True)
    total = con.execute(measures.measure_sql("cohort", [])).fetchone()
    cols = [c[0] for c in con.execute(measures.measure_sql("cohort", [])).description]
    k = dict(zip(cols, total))
    shown = {m.label: m.value for m in at.metric}
    assert shown["Complaints registered"] == f"{k['registered']:,}"
    assert shown["Closed within time allowed"] == f"{k['pct_within_time']:.1f}%"
    assert shown["Median time to close"] == f"{k['ttc_median_h']:,.1f} h"


def test_zone_and_category_filters_change_the_figures(built):
    at = run_app(built)
    all_reg = [m.value for m in at.metric if m.label == "Complaints registered"][0]
    at.multiselect(key="categories").set_value(["NO WATER"]).run()
    assert not at.exception
    assert [m.value for m in at.metric if m.label == "Complaints registered"][0] == "10"
    at.multiselect(key="zones").set_value(["ZONE 1"]).run()
    assert at.warning and "No complaints match" in at.warning[0].value
    at.multiselect(key="categories").set_value([]).run()
    assert at.warning and "at least one" in at.warning[0].value
    assert all_reg == "41"       # 30 + 10 + 1 open; billing excluded


def test_date_filter_narrows_the_period(built):
    at = run_app(built)
    at.date_input(key="date_range").set_value((date(2026, 3, 5), date(2026, 3, 5))).run()
    assert not at.exception
    n = int([m.value for m in at.metric if m.label == "Complaints registered"][0].replace(",", ""))
    con = duckdb.connect(str(built.data / "warehouse.duckdb"), read_only=True)
    assert n == con.execute("select count(*) from fact_complaint where in_measures and reg_date = DATE '2026-03-05'").fetchone()[0]


def test_ranked_table_puts_the_worst_zone_first(built):
    at = run_app(built)
    t = at.table[0].value
    assert list(t["Rank"]) == list(range(1, len(t) + 1))
    shown = [x for x in t["Within time allowed"] if x == x]      # drop missing values
    assert shown == sorted(shown)
    assert t["Zone"].iloc[0] == "ZONE 2"       # zone 2 carries the 14-hour no-water complaints, all late


def test_every_figure_can_be_reproduced_from_the_queries_shown(built):
    at = run_app(built)
    shown = "\n".join(c.value for c in at.code)
    opt = dd.options(dd.connect(built.data))
    q = dd.queries(dd.Filters(opt.date_min, opt.date_max, opt.categories, opt.zones), opt)
    assert all(sql in shown for sql in q.values())


def test_dashboard_without_built_data_says_what_to_do(env):
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert at.error and "rebuild" in at.error[0].value


def test_password_gate(built, monkeypatch):
    monkeypatch.setenv("DASHBOARD_PASSWORD", "s3cret")
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.metric and at.text_input[0].key == "password"
    at.text_input[0].set_value("wrong").run()
    assert at.error and not at.metric
    at.text_input[0].set_value("s3cret").run()
    assert len(at.metric) == 5


def test_queries_leave_out_a_filter_that_selects_everything():
    opt = dd.Options(date(2026, 3, 1), date(2026, 3, 31), "x", ("LEAKAGE", "NO WATER"), ("ZONE 1", "ZONE 2"))
    q = dd.queries(dd.Filters(date(2026, 3, 1), date(2026, 3, 31), ("LEAKAGE", "NO WATER"), ("ZONE 1",)), opt)
    assert "category IN" not in q["kpi"] and "zone_reporting IN ('ZONE 1')" in q["kpi"]


def test_filters_in_measure_sql(built):
    con = duckdb.connect(str(built.data / "warehouse.duckdb"), read_only=True)
    one = lambda **kw: con.execute(measures.measure_sql("cohort", [], filters=kw)).fetchone()[0]
    assert one() == 41 and one(category=["NO WATER"]) == 10
    assert one(zone=["ZONE 2"]) == con.execute(
        "select count(*) from fact_complaint where in_measures and zone_reporting = 'ZONE 2'").fetchone()[0]
    assert one(date=("2026-03-05", "2026-03-05"), category=["NO WATER"]) == 1
    assert one(category=[]) == 0                       # an empty selection matches nothing
    assert one(category=["O'Brien"]) == 0              # quotes are escaped, not executed
    with pytest.raises(ValueError, match="unknown filter"):
        measures.measure_sql("cohort", [], filters={"colour": ["red"]})


def test_hosted_entry_point_runs_the_dashboard_and_reruns_cleanly(built):
    """streamlit_app.py is what Streamlit Community Cloud runs; it must work on every rerun."""
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception and len(at.metric) == 5
    at.multiselect(key="categories").set_value(["NO WATER"]).run()
    assert not at.exception and [m.value for m in at.metric if m.label == "Complaints registered"][0] == "10"
