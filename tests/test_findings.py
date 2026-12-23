"""The findings report: answer first, at most six charts, at most three recommendations, and every
number traceable to a stored query (the report text has no numbers of its own)."""
import copy
import csv
import json
import re
from datetime import datetime, timedelta

import pytest

from civicpulse import findings
from civicpulse.config import ROOT
from conftest import row


def synthetic(env):
    """Twelve months of leak complaints in four zones plus some with no zone."""
    start = [(2025, 11), (2025, 12)] + [(2026, m) for m in range(1, 11)]
    for yy, mm in start:
        rows = []
        for z in ("ZONE 1", "ZONE 2", "ZONE 3", "ZONE 4", ""):
            for i in range(20):
                reg = datetime(yy, mm, 1 + i, 11, 0)
                k = (i + (1 if z == "ZONE 1" and i % 2 == 0 else 0)) % 5
                close = {0: reg + timedelta(days=6), 1: None}.get(k, reg + timedelta(hours=2))
                rows.append(row(f"{yy}{mm:02d}{z[-1:] or 'X'}{i:02d}", reg.strftime("%d-%m-%Y %H:%M"),
                                close.strftime("%d-%m-%Y %H:%M") if close else "", zone=z))
        env.load(f"{yy}-{mm:02d}", rows)
    env.build("2026-11-30 12:00:00")


@pytest.fixture
def built(env, tmp_path):
    synthetic(env)
    return findings.build(tmp_path / "out", data=env.data, strict=False), tmp_path / "out"


def test_template_contains_no_typed_numbers():
    assert findings.literal_digits(findings.TEMPLATE.read_text(encoding="utf-8")) == []


def test_every_number_in_the_report_and_chart_titles_comes_from_the_register(built):
    r, _ = built
    assert findings.untraced_numbers(r["body"], r["used"]) == []
    for t in r["titles"].values():
        assert findings.untraced_numbers(t, r["used"]) == []


def test_a_number_typed_into_the_text_would_be_caught(built):
    r, _ = built
    assert findings.untraced_numbers(r["body"] + " Only 37 were lost.", r["used"]) == ["37"]


def test_the_appendix_lists_every_number_with_an_existing_query(built):
    r, _ = built
    appendix = r["sections"]["appendix"]
    queries = {p.name for p in findings.QUERY_DIR.glob("Q[0-9][0-9]_*.sql")}
    for key, text in r["used"]:
        x = r["numbers"][key]
        assert f"| {text} | {x.label} |" in appendix
        assert x.query == "-" or any(q.startswith(x.query + "_") for q in queries)


def test_every_stored_query_is_documented_and_used():
    files = sorted(findings.QUERY_DIR.glob("Q[0-9][0-9]_*.sql"))
    assert len(files) >= 10
    for f in files:
        assert f.read_text(encoding="utf-8").startswith(f"-- {f.name[:3]}:"), f.name


def test_every_query_feeds_at_least_one_number(built):
    r, out = built
    used_queries = {x.query for x in r["numbers"].values()}
    stored = {p.name[:3] for p in findings.QUERY_DIR.glob("Q[0-9][0-9]_*.sql") if not p.name.startswith("Q00")}
    unused = stored - used_queries
    assert unused <= set(findings.CHARTS.values()), f"stored queries nothing reads: {unused}"   # Q06, Q08 feed charts only


def test_limits_on_charts_and_recommendations(built):
    r, _ = built
    template = findings.TEMPLATE.read_text(encoding="utf-8")
    charts = re.findall(r"\[\[chart (C\d)\]\]", template)
    assert 1 <= len(charts) <= 6 and len(set(charts)) == len(charts)
    assert set(charts) == set(r["titles"])
    recs = re.findall(r"(?m)^\d+\. ", r["sections"]["recs"])
    assert len(recs) == 3


def test_answer_comes_first_and_names_the_zones(built):
    r, out = built
    text = (out / "report.md").read_text(encoding="utf-8")
    first = text.split("\n\n")[1]                       # right after the title
    assert not first.startswith("#")
    assert r["numbers"]["worst1"].value in first and r["numbers"]["worst2"].value in first
    assert "miss the leak repair target most often" in first


def test_outputs_are_written(built):
    r, out = built
    assert {p.name for p in (out / "chart_data").glob("*.json")} >= {"C1_Q01.json", "C2_Q06.json", "C3_Q03.json", "C4_Q03.json", "C5_Q08.json"}
    reg = list(csv.DictReader((out / "numbers.csv").open()))
    assert {"key", "value", "stored_query", "what_it_is"} == set(reg[0])
    assert all(len(json.loads(p.read_text())) > 0 for p in (out / "chart_data").glob("*.json"))


# ---- the report refuses to be written when its story stops being true -------------------------

def good():
    n = {k: findings.Num(v, "Q02", "x") for k, v in {
        "late_change_lo": 0.3, "miss_change_lo": -0.3, "miss_change_hi": 3.1, "open_share_of_misses": 52.0,
        "od_pct_gt90": 82.0, "largest_group": 9, "_tie_out": 0.0}.items()}
    res = {"Q02": [{"z_vs_rest": 3.8}],
           "Q01": [{"is_worst": True, "rank_late": 1}, {"is_worst": True, "rank_late": 2}, {"is_worst": False, "rank_late": 3}],
           "Q05": [{"open_change_lo": -1.4, "open_change_hi": 1.1}]}
    return n, res


def test_story_check_passes_on_the_story_the_text_tells():
    findings.check_story(*good())


@pytest.mark.parametrize("what,mutate", [
    ("zones not separated", lambda n, r: r["Q02"][0].update(z_vs_rest=1.2)),
    ("not worst on closed-late", lambda n, r: r["Q01"][0].update(rank_late=5)),
    ("late rise no longer clear", lambda n, r: n["late_change_lo"].__setattr__("value", -0.2)),
    ("overall rise now clear", lambda n, r: n["miss_change_lo"].__setattr__("value", 0.4)),
    ("open share no longer flat", lambda n, r: r["Q05"][0].update(open_change_lo=0.5, open_change_hi=2.0)),
    ("open no longer about half", lambda n, r: n["open_share_of_misses"].__setattr__("value", 20.0)),
    ("open complaints not old", lambda n, r: n["od_pct_gt90"].__setattr__("value", 30.0)),
    ("a burst exists", lambda n, r: n["largest_group"].__setattr__("value", 40)),
    ("disagrees with measures", lambda n, r: n["_tie_out"].__setattr__("value", 0.7)),
])
def test_story_check_stops_the_report_when_the_data_no_longer_supports_it(what, mutate):
    n, res = good()
    n, res = copy.deepcopy(n), copy.deepcopy(res)
    mutate(n, res)
    with pytest.raises(findings.StoryChanged):
        findings.check_story(n, res)


def test_synthetic_data_does_not_pass_the_story_check(env, tmp_path):
    synthetic(env)
    with pytest.raises(findings.StoryChanged):
        findings.build(tmp_path / "x", data=env.data, strict=True)


# ---- on the client's files --------------------------------------------------------------------

REAL = ROOT / "data" / "raw"
needs_real = pytest.mark.skipif(len(list(REAL.glob("KJSL_complaints_20*.csv"))) != 12, reason="client files not present")


@needs_real
def test_the_committed_report_is_what_the_pipeline_produces(tmp_path):
    findings.build(tmp_path)
    for name in ("report.md", "numbers.csv", "chart_titles.json"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (ROOT / "findings" / name).read_text(encoding="utf-8"), name
    for p in (tmp_path / "chart_data").glob("*.json"):
        assert p.read_text() == (ROOT / "findings" / "chart_data" / p.name).read_text(), p.name


@needs_real
def test_the_answer_on_the_real_files():
    text = (ROOT / "findings" / "report.md").read_text(encoding="utf-8")
    first = text.split("\n\n")[1]
    assert first.startswith("Zone 4 and Zone 9 miss the leak repair target most often")
    assert "slightly worse" in first
    assert len(re.findall(r"\*\[Chart C\d", text)) == 5 and len(re.findall(r"(?m)^\d\. ", text)) == 3
