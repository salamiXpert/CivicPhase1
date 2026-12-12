"""Complaint service dashboard (R25, R26, R27, R28).

Run:  streamlit run src/civicpulse/dashboard.py
Reads data/marts/*.parquet (no personal data). Every figure comes from the queries in
dash_data.queries, which are built from the single set of measure definitions in measures.py;
the "Show the queries" panel prints them so any figure can be reproduced.
"""
from __future__ import annotations

import hmac
import os
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from civicpulse import dash_data as dd
from civicpulse.config import data_dir

SMALL_N = 30   # below this many complaints a percentage moves a lot on a few cases

st.set_page_config(page_title="Complaint service performance", page_icon="💧", layout="wide")
st.markdown("""
<style>
  html, body, [class*="css"] { font-size: 18px; }
  [data-testid="stMetricValue"] { font-size: 2.6rem; font-weight: 700; }
  [data-testid="stMetricLabel"] p { font-size: 1.05rem; }
  h1 { font-size: 2.2rem !important; } h2 { font-size: 1.6rem !important; margin-top: 1.4rem; }
  table { font-size: 1.1rem; width: 100%; } th { text-align: left !important; }
  .block-container { padding-top: 1.6rem; }
</style>""", unsafe_allow_html=True)


def password_ok() -> bool:
    """Optional gate: set DASHBOARD_PASSWORD (environment or Streamlit secrets) to require it."""
    pw = os.environ.get("DASHBOARD_PASSWORD")
    if pw is None:
        try:
            pw = st.secrets.get("DASHBOARD_PASSWORD")
        except Exception:
            pw = None
    if not pw:
        return True
    if st.session_state.get("authed"):
        return True
    entered = st.text_input("Password", type="password", key="password")
    if entered and hmac.compare_digest(entered, pw):
        st.session_state["authed"] = True
        st.rerun()
    elif entered:
        st.error("Wrong password.")
    return False


@st.cache_resource
def connection(stamp: float):
    return dd.connect()


def stamp() -> float:
    f = data_dir() / "marts" / "fact_complaint.parquet"
    return f.stat().st_mtime if f.exists() else 0.0


@st.cache_data(show_spinner=False)
def run(sql: str, stamp_: float) -> pd.DataFrame:
    return connection(stamp_).cursor().execute(sql).df()


def hours(v) -> str:
    return "-" if pd.isna(v) else f"{v:,.1f} h"


def pct(v) -> str:
    return "-" if pd.isna(v) else f"{v:.1f}%"


if not password_ok():
    st.stop()

try:
    st_ = stamp()
    con = connection(st_)
    opt = dd.options(con)
except dd.DashboardDataError as exc:
    st.error(str(exc))
    st.stop()

st.title("Complaint service performance")
st.caption(f"Kshipra Jal Seva Limited, Ujjain. Complaints registered {opt.date_min:%d %b %Y} to "
           f"{opt.date_max:%d %b %Y}. Figures as at {opt.as_of[:16]}. Billing complaints are not included.")

c1, c2, c3 = st.columns([2, 2, 2])
picked = c1.date_input("Registered between", value=(opt.date_min, opt.date_max), key="date_range",
                       min_value=opt.date_min, max_value=opt.date_max)
cats = c2.multiselect("Complaint type", opt.categories, default=list(opt.categories), key="categories")
zones = c3.multiselect("Zone", opt.zones, default=list(opt.zones), key="zones")

if not isinstance(picked, (tuple, list)) or len(picked) != 2:
    st.info("Pick an end date to finish the range.")
    st.stop()
if not cats or not zones:
    st.warning("Choose at least one complaint type and one zone.")
    st.stop()

f = dd.Filters(picked[0], picked[1], tuple(cats), tuple(zones))
q = dd.queries(f, opt)
kpi, zdf, mdf = run(q["kpi"], st_), run(q["zones"], st_), run(q["months"], st_)
flow, back = run(q["flow"], st_), run(q["backlog"], st_)

if int(kpi["registered"].iloc[0]) == 0:
    st.warning("No complaints match these filters.")
    st.stop()
k = kpi.iloc[0]
open_end = back.loc[back["date"] == pd.Timestamp(f.date_to), "open_eod"]
open_end = int(open_end.iloc[0]) if len(open_end) else 0

t = st.columns(5)
t[0].metric("Complaints registered", f"{int(k['registered']):,}")
t[1].metric("Closed within time allowed", pct(k["pct_within_time"]))
t[2].metric("Median time to close", hours(k["ttc_median_h"]))
t[3].metric("90th percentile time to close", hours(k["ttc_p90_h"]))
t[4].metric(f"Open at end of {f.date_to:%d %b}", f"{open_end:,}")
st.caption("Time to close runs from registration to the time the complaint was closed in the register. "
           "The time allowed depends on the complaint type; complaint types with no time allowed "
           "(tanker requests) are left out of the percentage.")

st.header("Which zones are closing complaints within the time allowed?")
z = zdf.copy()
z["_sort"] = z["pct_within_time"].fillna(1e9)
z = z.sort_values(["_sort", "registered"], ascending=[True, False]).reset_index(drop=True)
z.insert(0, "Rank", range(1, len(z) + 1))
z["Note"] = z["registered"].map(lambda n: "Few complaints" if n < SMALL_N else "")
show = z.rename(columns={"zone": "Zone", "registered": "Registered", "pct_within_time": "Within time allowed",
                         "ttc_median_h": "Median time to close", "ttc_p90_h": "90th percentile",
                         "open": "Still open", "open_overdue": "Open and overdue"})
show = show[["Rank", "Zone", "Registered", "Within time allowed", "Median time to close",
             "90th percentile", "Still open", "Open and overdue", "Note"]]
styled = (show.style.hide(axis="index")
          .format({"Registered": "{:,}", "Within time allowed": pct, "Median time to close": hours,
                   "90th percentile": hours, "Still open": "{:,}", "Open and overdue": "{:,}"})
          .bar(subset=["Within time allowed"], vmin=0, vmax=100, color="#9ecae1"))
st.table(styled)
st.caption(f"Worst zone first. Zone 7 includes 7A and 7B. 'Few complaints' means fewer than {SMALL_N} "
           "in the period, so the percentage can swing on a handful of cases.")

st.header("Is it getting better or worse?")
mm = mdf.copy()
mm["Within time allowed (%)"] = mm["pct_within_time"]
base = alt.Chart(mm).encode(x=alt.X("reg_month:N", title="Month registered", axis=alt.Axis(labelAngle=-45)),
                            y=alt.Y("Within time allowed (%):Q", scale=alt.Scale(domain=[0, 100])))
st.altair_chart((base.mark_line(point=True, strokeWidth=3)).properties(height=300)
                .configure_axis(labelFontSize=14, titleFontSize=15), width="stretch")

st.header("Complaints each day")
long = flow.melt("date", ["opened", "closed"], var_name="What", value_name="Complaints")
long["What"] = long["What"].map({"opened": "Registered", "closed": "Closed"})
st.altair_chart(alt.Chart(long).mark_line(strokeWidth=2).encode(
    x=alt.X("date:T", title="Day"), y=alt.Y("Complaints:Q"), color=alt.Color("What:N", title=None))
    .properties(height=300).configure_axis(labelFontSize=14, titleFontSize=15)
    .configure_legend(labelFontSize=15), width="stretch")

st.header("Complaints still open at the end of each day")
st.altair_chart(alt.Chart(back).mark_area(opacity=0.35, line=True).encode(
    x=alt.X("date:T", title="Day"), y=alt.Y("open_eod:Q", title="Open complaints"))
    .properties(height=300).configure_axis(labelFontSize=14, titleFontSize=15), width="stretch")
if len(back):
    last = back.iloc[-1]
    st.caption(f"On {pd.Timestamp(last['date']):%d %b %Y}: {int(last['open_eod']):,} open, median age "
               f"{last['median_age_h'] / 24:,.1f} days, oldest {last['oldest_age_h'] / 24:,.0f} days.")

with st.expander("Show the queries behind these figures"):
    st.write("Every figure above comes from one of these queries, run on the tables in `data/marts`. "
             "The definitions are in `docs/measure_definitions.md`.")
    for name, title in [("kpi", "Headline figures"), ("zones", "Zone table"), ("months", "Monthly trend"),
                        ("flow", "Complaints each day"), ("backlog", "Open at end of each day")]:
        st.markdown(f"**{title}**")
        st.code(q[name], language="sql")
