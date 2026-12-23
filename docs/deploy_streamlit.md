# Hosting the dashboard on Streamlit Community Cloud

The dashboard is a Streamlit app (`streamlit_app.py` runs `src/civicpulse/dashboard.py`). It reads only
`data/marts/*.parquet`, which hold no names or phone numbers, so the raw files never leave your machine.

## One-off setup

1. **Build the data locally** (raw files in `data/raw/`):
   `python -m civicpulse rebuild --expect-total 31845`
2. **Test it locally:** `pip install -r requirements.txt` then `streamlit run streamlit_app.py`.
3. **Put the project on GitHub as a private repository.** `.gitignore` already keeps `data/raw`, `data/stage`
   and the DuckDB file out, and lets `data/marts/*.parquet` in. Check before you push:
   `git status` must not list anything under `data/raw` or `data/stage`, and must list `data/marts/*.parquet`.
4. **Deploy:** go to https://share.streamlit.io, sign in with GitHub, **Create app**, choose the repository and
   branch, set **Main file path** to `streamlit_app.py`. Open **Advanced settings**, pick Python 3.11 or later, and in
   **Secrets** paste: `DASHBOARD_PASSWORD = "choose-a-password"`. Click **Deploy**. You get an address like
   `https://your-app-name.streamlit.app`.
5. **Restrict who can open it.** In the app's **Share** menu, set it to private and invite the client users by email,
   on top of the password. The data is the client's and the BRD marks the project confidential.

## Every month

```
python -m civicpulse load data/raw/KJSL_complaints_2026_11.csv
python -m civicpulse build
git add data/marts && git commit -m "Load November 2026" && git push
```
The app redeploys by itself after the push.

## Things to know

* Free apps go to sleep after a period with no visitors and take a few seconds to wake. Open the address
  before the Monday review.
* The marts include complaint numbers and localities, which are not personal data under Annexure A.3. If the client
  wants them out of GitHub, keep the repository private, or host from a machine that holds the marts instead:
  `docker build -t civicpulse . && docker run -p 8501:8501 -v $PWD/data:/app/data -e DASHBOARD_PASSWORD=... --entrypoint streamlit civicpulse run streamlit_app.py --server.address 0.0.0.0`
* The findings report is not part of the Streamlit app. It is a document; export it from the doc as Word or PDF,
  or read `findings/report.md`.
