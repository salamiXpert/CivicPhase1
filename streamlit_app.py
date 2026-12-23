"""Entry point for hosting the dashboard on Streamlit Community Cloud (or `streamlit run streamlit_app.py`).

Streamlit runs this file from the repository root. It makes `src/` importable and runs the
dashboard script afresh on every interaction (a plain import would only run it once).
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
runpy.run_path(str(ROOT / "src" / "civicpulse" / "dashboard.py"), run_name="__main__")
