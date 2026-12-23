"""Findings report: which zones miss the leak repair target, and is it getting better or worse?

Every number in the report comes from a stored query in findings/queries/. This module runs them,
collects the results as a register of named numbers (each tied to its query), and fills a template
that contains no numbers of its own. It refuses to write the report when the data no longer supports
what the template says (see `check_story`), and the appendix it writes lists every number in the
report with the query it came from.
"""
from __future__ import annotations

import csv
import json
import re
import string
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from . import dash_data, measures, review
from .config import ROOT

QUERY_DIR = ROOT / "findings" / "queries"
TEMPLATE = ROOT / "findings" / "report_template.md"
SECTIONS = ["lead", "found", "sure", "recs", "appendix"]   # "titles" feeds the chart titles only
CHARTS = {"C1": "Q01", "C2": "Q06", "C3": "Q03", "C3h": "Q04", "C4": "Q03", "C5": "Q08"}
DASH = "Complaint type = Leakage"


class StoryChanged(RuntimeError):
    """The data no longer supports what the report text says; the text needs a human."""


@dataclass
class Num:
    value: object
    query: str
    label: str
    dash: str = ""


def month_name(m: str) -> str:
    return datetime.strptime(m, "%Y-%m").strftime("%B %Y")


def zone_name(z: str) -> str:
    return z.title() if z != "UNALLOCATED" else "No zone"


def run_queries(con) -> dict[str, list[dict]]:
    con.execute((QUERY_DIR / "Q00_views.sql").read_text(encoding="utf-8"))
    out = {}
    for f in sorted(QUERY_DIR.glob("Q[0-9][0-9]_*.sql")):
        if f.name.startswith("Q00"):
            continue
        cur = con.execute(f.read_text(encoding="utf-8"))
        cols = [c[0] for c in cur.description]
        out[f.name[:3]] = [dict(zip(cols, r)) for r in cur.fetchall()]
    return out


def numbers(res: dict[str, list[dict]], fp: str, tie_out: float) -> dict[str, Num]:
    n: dict[str, Num] = {}

    def put(key, value, q, label, dash=""):
        n[key] = Num(value, q, label, dash)

    o = res["Q02"][0]
    zones = res["Q01"]
    worst = [z for z in zones if z["is_worst"]]
    worst.sort(key=lambda z: -z["miss_pct"])
    w1, w2 = worst[0], worst[1]
    rest = [z for z in zones if not z["is_worst"]]
    rest_named = [z for z in rest if z["zone"] != "UNALLOCATED"]
    third = max(rest, key=lambda z: z["miss_pct"])
    un = next((z for z in zones if z["zone"] == "UNALLOCATED"), None)
    for i, w in enumerate((w1, w2), 1):
        put(f"worst{i}", zone_name(w["zone"]), "Q01", ("Zone with the highest leak miss rate" if i == 1 else "Zone with the second highest leak miss rate"), DASH)
        put(f"w{i}_pct", w["miss_pct"], "Q01", f"Share of leak complaints in {zone_name(w['zone'])} that missed the target", DASH + f", Zone = {zone_name(w['zone'])}: 100 minus Within time allowed")
        put(f"w{i}_n", w["n"], "Q01", f"Leak complaints in {zone_name(w['zone'])}", DASH + f", Zone = {zone_name(w['zone'])}: Registered")
        put(f"w{i}_late_pct", w["late_pct"], "Q01", f"Share of leak complaints in {zone_name(w['zone'])} closed late")
    put("third", zone_name(third["zone"]), "Q01", "The zone with the next highest miss rate")
    put("third_pct", third["miss_pct"], "Q01", "Miss rate in that zone")
    put("rest_min_pct", o["rest_min_pct"], "Q02", "Lowest miss rate among the other zones")
    put("rest_max_pct", o["rest_max_pct"], "Q02", "Highest miss rate among the other zones")
    put("rest_late_min", min(z["late_pct"] for z in rest_named), "Q01", "Lowest closed-late share among the other zones")
    put("rest_late_max", max(z["late_pct"] for z in rest_named), "Q01", "Highest closed-late share among the other zones")
    put("worst_pct", o["worst_pct"], "Q02", "Miss rate in the two worst zones together")
    put("rest_pct", o["rest_pct"], "Q02", "Miss rate in all other leak complaints")
    put("worst_missed", o["worst_missed"], "Q02", "Leak complaints that missed the target in the two worst zones")
    put("miss_pct", o["miss_pct"], "Q02", "Share of all leak complaints that missed the target", DASH + ": 100 minus Closed within time allowed")
    put("late_pct", o["late_pct"], "Q02", "Share of all leak complaints closed late")
    put("open_all", o["open_overdue_pct"], "Q02", "Share of all leak complaints still open past the target")
    put("missed", o["missed"], "Q02", "Leak complaints that missed the target")
    put("allowed_hours", o["allowed_hours"], "Q02", "Working hours allowed to close a leak complaint (targets file)")
    put("excess_misses", o["excess_misses"], "Q02", "Misses in the two worst zones above what the other zones' rate would give")
    put("excess_share", o["excess_share_of_misses"], "Q02", "That excess as a share of all misses")
    put("open_share_of_misses", o["open_share_of_misses"], "Q02", "Share of all misses that are still-open complaints")
    put("unalloc_n", un["n"] if un else 0, "Q01", "Leak complaints with no zone")
    put("unalloc_pct", un["miss_pct"] if un else 0.0, "Q01", "Miss rate among leak complaints with no zone")
    h = {r["half"]: r for r in res["Q04"]}
    f, l = h["first"], h["last"]
    put("half_months", f["months"], "Q04", "Months in each half of the year")
    for k, r in (("first", f), ("last", l)):
        put(f"{k}_miss", r["miss_pct"], "Q04", f"Miss rate, {k} six months")
        put(f"{k}_late", r["late_pct"], "Q04", f"Share closed late, {k} six months")
        put(f"{k}_open", r["open_overdue_pct"], "Q04", f"Share still open past target, {k} six months")
        put(f"{k}_median", r["median_hours"], "Q04", f"Median hours to close, {k} six months")
        put(f"{k}_p90", r["p90_hours"], "Q04", f"90th percentile hours to close, {k} six months")
    c = res["Q05"][0]
    for k in ("miss", "late"):
        put(f"{k}_change", c[f"{k}_change"], "Q05", f"Change in {k} share, points")
        put(f"{k}_change_lo", c[f"{k}_change_lo"], "Q05", f"Low end of the likely range of that change")
        put(f"{k}_change_hi", c[f"{k}_change_hi"], "Q05", f"High end of the likely range of that change")
    s7 = res["Q07"][0]
    put("months", s7["months"], "Q07", "Months of data")
    put("months_worst_higher", s7["months_worst_higher"], "Q07", "Months in which the two worst zones were above the rest")
    zh = {(r["zone"], r["half"]): r["miss_pct"] for r in res["Q10"]}
    for i, w in enumerate((w1, w2), 1):
        put(f"w{i}_first", zh[(w["zone"], "first")], "Q10", f"Miss rate in {zone_name(w['zone'])}, first six months")
        put(f"w{i}_last", zh[(w["zone"], "last")], "Q10", f"Miss rate in {zone_name(w['zone'])}, last six months")
    m = res["Q03"]
    peak = max(m, key=lambda r: r["n"])
    put("first_n", m[0]["n"], "Q03", "Leak complaints in the first month", DASH + ": Registered, date range = that month")
    put("first_month_name", month_name(m[0]["reg_month"]), "Q03", "First month")
    put("peak_n", peak["n"], "Q03", "Leak complaints in the busiest month", DASH + ": Registered, date range = that month")
    put("peak_month_name", month_name(peak["reg_month"]), "Q03", "Busiest month")
    put("last_n", m[-1]["n"], "Q03", "Leak complaints in the last month", DASH + ": Registered, date range = that month")
    put("last_month_name", month_name(m[-1]["reg_month"]), "Q03", "Last month")
    put("prev_n", m[-2]["n"], "Q03", "Leak complaints in the month before the last", DASH + ": Registered, date range = that month")
    put("prev_month_name", month_name(m[-2]["reg_month"]), "Q03", "Month before the last")
    put("data_from_name", month_name(m[0]["reg_month"]), "Q03", "First month of data")
    put("data_to_name", month_name(m[-1]["reg_month"]), "Q03", "Last month of data")
    s = res["Q09"][0]
    put("od_n", s["n"], "Q09", "Leak complaints still open past the target")
    put("od_median", s["median_age_days"], "Q09", "Median age in days of those complaints")
    put("od_pct_gt90", s["pct_older_than_90_days"], "Q09", "Share of them older than the cutoff")
    put("age_cutoff_days", s["age_cutoff_days"], "Q09", "Age cutoff in days")
    put("as_of_date", s["as_of_date"], "Q09", "When the register was exported (latest time in the files)")
    b = res["Q11"][0]
    put("largest_group", b["largest_group"], "Q11", "Most leak complaints in one zone within the window")
    put("window_hours", b["window_hours"], "Q11", "Window in hours")
    put("fingerprint", fp, "-", "Short hash of the twelve raw files as loaded")
    put("_tie_out", tie_out, "Q02", "Check: within-time share from the shared measure definitions minus Q02's")
    return n


def check_story(n: dict[str, Num], res: dict) -> None:
    """The template says things that are only true for some data. Stop if they stop being true."""
    v = lambda k: n[k].value
    z = res["Q02"][0]["z_vs_rest"]
    probs = []
    if z < 3:
        probs.append(f"the two worst zones are not clearly separated from the rest (z = {z:.1f}, needs 3)")
    if not all(w["rank_late"] <= 2 for w in res["Q01"] if w["is_worst"]):
        probs.append("the two worst zones are not also the two worst on closed-late alone")
    if not (v("late_change_lo") > 0 and v("miss_change_lo") < 0 < v("miss_change_hi")):
        probs.append("the late-repair rise is not clear, or the overall rise is now clear; the 'slightly worse' story needs rewording")
    ch = res["Q05"][0]
    if not (ch["open_change_lo"] < 0 < ch["open_change_hi"]):
        probs.append("the share still open past target is no longer flat")
    if not 40 <= v("open_share_of_misses") <= 60:
        probs.append("still-open complaints are no longer about half of the misses")
    if v("od_pct_gt90") < 50:
        probs.append("most still-open complaints are no longer older than the age cutoff")
    if v("largest_group") >= 30:
        probs.append("a burst-sized group of complaints exists; the 'no bursts' sentence is wrong")
    if abs(v("_tie_out")) > 1e-9:
        probs.append("Q02 disagrees with the shared measure definitions")
    if probs:
        raise StoryChanged("; ".join(probs))


def render(template: str, n: dict[str, Num]) -> tuple[str, list[tuple[str, str]]]:
    """Fill {placeholders}; return the text and the (key, shown value) pairs in order of use."""
    used: list[tuple[str, str]] = []
    out = []
    for lit, field, spec, _ in string.Formatter().parse(template):
        out.append(lit)
        if field is None:
            continue
        text = format(n[field].value, spec or "")
        if (field, text) not in used:
            used.append((field, text))
        out.append(text)
    return "".join(out), used


def literal_digits(template: str) -> list[str]:
    """Digits typed into the template outside {placeholders}: there must be none."""
    t = re.sub(r"\{[^}]*\}", "", template)
    t = re.sub(r"\[\[[^\]]*\]\]", "", t)          # [[chart C1]] and [[appendix_table]] markers
    t = re.sub(r"(?m)^\s*\d+\.\s", "", t)           # "1." list markers
    t = re.sub(r"(?m)^C\d: ", "", t)                  # "C1: " chart title labels
    return re.findall(r"\d+", t)


def untraced_numbers(body: str, used: list[tuple[str, str]]) -> list[str]:
    """Numbers in the report body that are not one of the values rendered from the register.
    Names and dates that contain digits ("Zone 4", "30 November 2026") are removed first."""
    numeric = {t for _, t in used if re.fullmatch(r"-?[\d,]+(\.\d+)?", t)}
    text = body
    for t in sorted({t for _, t in used if t not in numeric}, key=len, reverse=True):
        text = text.replace(t, " ")
    text = re.sub(r"(?m)^\s*\d+\.\s", "", text)      # list markers
    text = re.sub(r"\*\[Chart C\d.*?\]\*|\[\[chart C\d\]\]", "", text)
    text = text.replace("`python -m civicpulse findings`", "")
    return [t for t in re.findall(r"-?\d+(?:,\d{3})*(?:\.\d+)?", text) if t not in numeric]


def appendix_table(used: list[tuple[str, str]], n: dict[str, Num]) -> str:
    rows = ["| Number as shown | What it is | Stored query | Dashboard |", "|---|---|---|---|"]
    for key, text in used:
        x = n[key]
        qfile = "-" if x.query == "-" else next(p.name for p in QUERY_DIR.glob(f"{x.query}_*.sql"))
        rows.append(f"| {text} | {x.label} | {qfile} | {x.dash or '-'} |")
    return "\n".join(rows)


def chart_data(res: dict, n: dict[str, Num]) -> dict[str, list[dict]]:
    w = [n["worst1"].value, n["worst2"].value]
    wl = f"{w[0]} and {w[1]}"
    mlabel = lambda m: datetime.strptime(m, "%Y-%m").strftime("%b %y")
    allm = n["miss_pct"].value
    return {
        "C1": [{"zone": zone_name(z["zone"]), "miss_pct": z["miss_pct"], "lo": z["miss_lo"], "hi": z["miss_hi"],
                "n": z["n"], "worst": bool(z["is_worst"]), "all_zones_pct": allm} for z in res["Q01"]],
        "C2": [{"month": mlabel(r["reg_month"]), "group": wl if r["grp"] == "worst" else "All other zones",
                "miss_pct": r["miss_pct"], "n": r["n"]} for r in res["Q06"]],
        "C3": [x for r in res["Q03"] for x in (
            {"month": mlabel(r["reg_month"]), "kind": "Closed late", "pct": r["late_pct"]},
            {"month": mlabel(r["reg_month"]), "kind": "Still open past target", "pct": r["open_overdue_pct"]})],
        "C4": [{"month": mlabel(r["reg_month"]), "n": r["n"]} for r in res["Q03"]],
        # bands c and d in Q08 are the ones older than the 90-day cutoff in Q09
        "C5": [{"age_band": r["age_band"][3:], "n": r["n"], "over_cutoff": r["age_band"][0] in "cd",
                 "cutoff_days": res["Q09"][0]["age_cutoff_days"]} for r in res["Q08"]],
        "C3h": [{"half": h["half"], "from": mlabel(h["from_month"]), "to": mlabel(h["to_month"]),
                 "late_pct": h["late_pct"], "open_pct": h["open_overdue_pct"]}
                for h in sorted(res["Q04"], key=lambda r: r["from_month"])],
    }


def build(out_dir: Path | None = None, data=None, strict: bool = True) -> dict:
    out_dir = out_dir or ROOT / "findings"
    con = dash_data.connect(data)
    res = run_queries(con)
    # tie-out to the shared measure definitions (the dashboard's figure)
    cur = con.execute(measures.measure_sql("cohort", [], filters={"category": ["LEAKAGE"]}))
    cols = [c[0] for c in cur.description]
    shared = dict(zip(cols, cur.fetchone()))
    tie = shared["pct_within_time"] - res["Q02"][0]["within_pct"]
    n = numbers(res, review.fingerprint(data), tie)
    if strict:
        check_story(n, res)
    template = TEMPLATE.read_text(encoding="utf-8")
    text, used = render(template, n)
    text = text.replace("[[appendix_table]]", appendix_table(used, n))
    parts = re.split(r"<!-- section: (\w+) -->\n", text)
    sections = {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}
    titles = dict(line.split(": ", 1) for line in sections.pop("titles").splitlines() if line.strip())
    charts = chart_data(res, n)
    (out_dir / "chart_data").mkdir(parents=True, exist_ok=True)
    for k, rows in charts.items():
        rounded = [{c: (round(v, 2) if isinstance(v, float) else v) for c, v in r.items()} for r in rows]
        (out_dir / "chart_data" / f"{k}_{CHARTS[k]}.json").write_text(json.dumps(rounded, indent=1), encoding="utf-8")
    with (out_dir / "numbers.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "value", "stored_query", "what_it_is"])
        for k, x in n.items():
            w.writerow([k, x.value, x.query, x.label])
    body = "\n\n".join(sections[s] for s in SECTIONS)
    body = re.sub(r"\[\[chart (C\d)\]\]", lambda m: f"*[Chart {m.group(1)}: data in findings/chart_data/{m.group(1)}_{CHARTS[m.group(1)]}.json]*", body)
    (out_dir / "report.md").write_text(f"# Leak repairs: which zones miss the target, and is it getting worse?\n\n{body}\n",
                                       encoding="utf-8")
    (out_dir / "chart_titles.json").write_text(json.dumps(titles, indent=1), encoding="utf-8")
    body_only = "\n\n".join(sections[s] for s in SECTIONS if s != "appendix")
    return {"body": body_only, "sections": sections, "numbers": n, "charts": charts, "titles": titles, "used": used, "results": res}
