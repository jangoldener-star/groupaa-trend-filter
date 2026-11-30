# 10-Month Trend Filter (2270 Financial Modeling, NOVA SBE)

Interactive app and source code for our group assignment in 2270 Financial Modeling.

- **Live app:** https://groupaa-trend-filter.streamlit.app
- **Repository:** https://github.com/jangoldener-star/groupaa-trend-filter

## Strategy

At each month-end, the portfolio holds 100% SPY for the next month if SPY's close is above its trailing 10-month simple moving average; otherwise it holds 100% SHY. The signal is lagged one month, so no return uses a same-month signal. Benchmark: SPY buy-and-hold. Base case: 10-month lookback, 5 bps per dollar traded, 0% risk-free rate. Sample: May 2003 to October 2026 (282 monthly returns).

In the app, the user can change the lookback (6 to 12 months) and the trading cost (0 to 20 bps) and see the resulting performance, drawdowns and comparison with SPY.

## Files

- `app/streamlit_app.py`: Streamlit app
- `src/financial_modeling/`: data retrieval, signal, portfolio and metric code (the same code the notebook uses)
- `trend_filter.py`: command-line version of the backtest
- `requirements.txt`: dependencies

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Command-line backtest: `python trend_filter.py` (see `python trend_filter.py --help`).

## Data

Monthly SPY and SHY prices are retrieved at runtime from Yahoo Finance's public chart endpoint (raw close for the signal, adjusted close for total returns). No data files are stored in this repository. The endpoint is unofficial and may change or throttle.

## AI use

OpenAI Codex and Anthropic Claude were used for strategy drafting, code, the app and review. The group checked the calculations and is responsible for the work.

Historical backtest results are not forecasts or investment advice.
