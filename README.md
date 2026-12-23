# CivicPulse Release 1.0: complaint analytics for Kshipra Jal Seva Limited

This covers BRD requirements **R1-R14** (loading, checking, organising, measures), the first dashboard
(R25-R28) and the findings report (R29-R30). Not yet built: incidents (R15-R17), overdue list (R20), the
regulator's return (R22-R24), the data quality note (R7).

## Run it

```bash
pip install -e ".[dev]"
# put the twelve monthly files and KJSL_complaints_targets.csv in data/raw/ (never commit them)
python -m civicpulse rebuild --expect-total 31845    # everything from the raw files, one command
python -m pytest                                      # 104 tests (the real-data tests need the raw files)
streamlit run src/civicpulse/dashboard.py             # the dashboard (pip install -e ".[dashboard]")
```

Or in Docker: `docker build -t civicpulse . && docker run -v $PWD/data:/app/data civicpulse`

| Command | What it does |
|---|---|
| `load FILE [FILE...]` | Load one month (R1). Any order. Safe to repeat (R2). Appends to the run log (R3). |
| `build [--as-of TS]` | Build dimensions, fact, daily table and measures from the loaded months (R8-R14). |
| `rebuild [--raw DIR] [--expect-total N]` | Wipe, load every month, build, check the counts. |
| `check` | Rows read = loaded + set aside for every month, against the files on disk (R6). |
| `runlog` | Show the run log. |
| `measures --set cohort --by reg_month,category [--sql]` | Query a measure at any cut, or print the exact SQL (R28). |
| `findings [--out DIR]` | Regenerate the findings report text, number register and chart data from the stored queries in `findings/`. |
| `review-figures [--write PATH]` | The three dry-run review figures, each computed two ways (acceptance 3). |
| `docs` | Print measure definitions as markdown. |

Next month's file: `python -m civicpulse load data/raw/KJSL_complaints_2026_11.csv && python -m civicpulse build`. No code change.

## How the pieces fit

```
data/raw/*.csv ──load──> data/stage/clean/month=YYYY-MM.parquet     (rows that passed)
                     └─> data/stage/rejects/month=YYYY-MM.parquet   (rows set aside, with reason code)
                     └─> data/stage/run_log.jsonl                   (one line per load)
clean parquet ──build (sql/*.sql)──> data/warehouse.duckdb + data/marts/*.parquet
   dim_category, dim_zone, dim_calendar, fact_complaint, agg_daily, m_cohort, m_backlog_daily, m_flow_daily
```

| Requirement | Where |
|---|---|
| R1 load one month at a time, any order | `load.py`: each month owns one Parquet file |
| R2 reload creates no duplicates | the month's files are replaced whole, atomically |
| R3 run log | `stage/run_log.jsonl`: file, hash, rows read/loaded/set aside, corrected, seconds, reasons, warnings |
| R4, R5, R6 checks | `checks.py`, `contract.py`, `docs/validation_rules.md` |
| R8 tables from documented SQL | `sql/*.sql`, numbered, commented |
| R9 daily table | `sql/50_agg_daily.sql` |
| R10 each measure defined once | `measures.py` is the only place; `docs/measure_definitions.md` is generated from it |
| R11-R14 measures | `m_cohort`, `m_flow_daily`, `m_backlog_daily` |

## Dashboard

`streamlit run src/civicpulse/dashboard.py`. Filters for date, complaint type and zone; headline figures;
a ranked table of zones (worst first); a monthly within-time trend; complaints per day; and the backlog
per day. "Show the queries" prints the SQL behind every figure. It reads only `data/marts/*.parquet`
(no personal data), so it can be hosted without the raw files; set `DASHBOARD_PASSWORD` to require a
password. Every query runs in well under a second on the real data (target: 2 s, R27).

## Hosting the dashboard

See `docs/deploy_streamlit.md` (Streamlit Community Cloud: `streamlit_app.py` + `requirements.txt`, private repo,
password in the app's secrets, marts committed, raw files never).

## Findings report

See `findings/README.md`. Every number in the report comes from a stored query in `findings/queries/`;
the report template has no numbers of its own, and the generator stops if the data no longer supports the text.

## Agreeing the definitions

`docs/measure_signoff.md` is the plain-language sheet for the client (questions in Part B, signature in
Part C). Record their answers in `docs/client_answers.md`. `docs/review_figures.md` holds the dry-run
review figures with queries that reproduce them, plus a blank form for the three the client picks.

## Personal data

`CONSUMER` and `MOBILE` are dropped the moment a file is read. They are not in any Parquet file, table,
log or test output. `data/` is git-ignored. A test checks every output for them.

## Decisions to confirm with the client

See `docs/decision_log.md`. The ones that can change a figure: D1 (clock stop), D2 (September
timezone), D6 (Zone 7 split), D9 (tanker requests), D4 (export time).
