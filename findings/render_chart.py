"""Print one chart's widget code on a single line, with its rows and title filled in.
Usage: python findings/render_chart.py C1   (the code is what the doc's chart widget holds)"""
import json, re, sys
from pathlib import Path
here = Path(__file__).parent
k = sys.argv[1]
rows = json.loads(next((here / "chart_data").glob(f"{k}_*.json")).read_text())
extra = {n: json.loads(p.read_text()) for n in ("C3h",) if (p := next((here / "chart_data").glob(f"{n}_*.json"), None))}
title = json.loads((here / "chart_titles.json").read_text())[k]
code = (here / "chart_widgets" / f"{k}.js").read_text()
code = code.replace("__ROWS__", json.dumps(rows, separators=(",", ":"))).replace("__HALVES__", json.dumps(extra.get("C3h", []), separators=(",", ":")))
code = code.replace("__TITLE__", title.replace("'", "’"))
print(re.sub(r"\s*\n\s*", " ", code).strip())
