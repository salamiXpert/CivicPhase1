# Findings report

Answers the client's question: which zones miss the leak repair target most often, and is it getting
better or worse over the twelve months? The report itself is a Claude Doc (title: "Leak repairs: which
zones miss the target, and is it getting worse?"). This folder is where its text, numbers and charts come from.

```
python -m civicpulse findings        # regenerates everything below from the loaded data
```

| File | What it is |
|---|---|
| `queries/Q00_views.sql` ... `Q11_*.sql` | The stored queries. Every number in the report comes from one of them. Each starts with a comment saying what it answers and which dashboard filters reproduce it. |
| `report_template.md` | The report text. It contains **no numbers**: every figure is a `{placeholder}` filled from a query. A test fails if a digit is typed into it. |
| `report.md` | The report as generated: lead paragraph, findings, how sure we are, recommendations, and the appendix that lists every number with its query. |
| `numbers.csv` | The register: each named number, its value and the query it came from. |
| `chart_data/C*.json`, `chart_titles.json` | The exact rows and titles drawn in the five charts. |
| `chart_widgets/C*.js`, `render_chart.py` | The chart code held in the doc, with the data rows filled in from `chart_data`. |

## Guards

* `python -m civicpulse findings` **refuses to write the report** if the data stops supporting what the text says
  (the two worst zones no longer clearly apart from the rest, the late-repair rise no longer clear, open complaints no
  longer about half the misses, a burst-sized cluster appearing, or the queries disagreeing with the dashboard's
  measure definitions). The text then needs a human to rewrite it.
* Tests check: no typed numbers in the template; every number in the body and the chart titles was rendered from the
  register; at most six charts and exactly three recommendations; the answer is the first paragraph; the committed
  `report.md` is exactly what the pipeline produces from the client's files.

## Updating the doc

The doc was written from `report.md` and the chart code from `chart_widgets/`. After new data or new client
answers: run `findings`, then update the doc's text from `report.md` and each chart from `render_chart.py CN`.
