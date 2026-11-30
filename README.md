# 2270 Financial Modeling — Trend Filter project

This folder is the shareable project repository for the group assignment. It contains the prospectus PDF, Jupyter notebook, Streamlit app, source modules, and the requested `trend_filter.py` command-line runner.

## Run the backtest

From this folder, install the packages and run the live-data version:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python trend_filter.py
```

The default run requests monthly SPY and SHY prices from Yahoo Finance. To run without a live request, use the dated snapshot included for local troubleshooting:

```bash
python trend_filter.py --source snapshot
```

Both commands write monthly results to `output/trend_filter_monthly_results.csv`. Useful options include `--start`, `--end`, `--lookback`, `--cost-bps`, and `--output`; see `python trend_filter.py --help`.

## Open the other deliverables

- Prospectus: `deliverables/2270_Trend_Filter_Prospectus.pdf`
- Notebook: `notebooks/2270_group_assignment.ipynb` (also opens in Google Colab)
- Interactive app: `app/streamlit_app.py`; launch with `streamlit run app/streamlit_app.py`
- Strategy and review notes: `docs/`

The notebook and Streamlit app retrieve current data at runtime. The included CSV is a dated troubleshooting snapshot, not a substitute for the assignment's API-based data workflow and not a file to upload as a separate Moodle submission.

## Assignment status

This is an AI-generated working draft. The group needs to review the analysis, make and document its own decisions, enter the Moodle group name and member names, and complete any required AI-use disclosure. The optional app bonus still requires a public GitHub repository and a deployed Streamlit URL; the draft does not claim that deployment is complete.

The data module uses Yahoo Finance's public chart endpoint, which is unofficial and may throttle or change. Review provider terms and suitability before public deployment. Historical backtest results are not forecasts or investment advice.
