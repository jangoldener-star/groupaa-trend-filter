# 10-Month Trend Filter (SPY / SHY) – Streamlit app

**2270 Financial Modeling · Nova SBE · Moodle group AA**
Sem Van Rijthoven (77942) · Jan Goldener (79671) · Gérard Sigg (81093) · Jonas Fischer (82716) · Madalena Marreiros dos Santos (80716) · Marta Pereira (56686)

**Live app:** https://groupaa-trend-filter.streamlit.app
**Source code:** https://github.com/jangoldener-star/groupaa-trend-filter

Interactive version of the strategy in our prospectus and notebook (`2270_GroupAA_TrendFilter.ipynb`).
At each month-end the strategy holds SPY for the next month if SPY's price is above its average of the last
*n* month-end prices, and otherwise holds SHY (1–3 year U.S. Treasuries). Benchmark: SPY buy-and-hold.

The user can change three assumptions and immediately sees the resulting performance measures and the comparison
with the benchmark (cumulative performance, drawdowns, calendar-year returns, full table of measures, sensitivity grid):

| Assumption | Range | Base case (prospectus) |
|---|---|---|
| Moving-average lookback | 6–12 months | 10 months |
| Transaction cost | 0–20 bp per dollar traded | 5 bp |
| Risk-free rate (Sharpe, alpha) | 3-month T-bill (^IRX) or 0% | 3-month T-bill |

With the base-case settings the app reproduces the trend-filter and SPY columns of Table 1 of the prospectus
(CAGR 9.69% vs 11.39%, volatility 10.15% vs 14.41%, Sharpe 0.80 vs 0.70, alpha 3.20%, max drawdown −24.69% vs −50.78%).
With the 0% option it reproduces the robustness check in prospectus Section 4 (Sharpe 0.97 vs 0.82, alpha 4.09%).
The static 80/20 comparison portfolio is reported in the notebook and prospectus only.

## Repository contents

| File | Purpose |
|---|---|
| `streamlit_app.py` | The app (user interface, charts, tables) |
| `trend_filter.py` | Data retrieval, backtest and performance measures – identical to the notebook's functions |
| `requirements.txt` | Python dependencies |
| `data/yahoo_monthly_snapshot.csv` | Fallback copy of the same Yahoo monthly data (SPY, SHY, ^IRX, Jul 2002 – Oct 2026), used only if the Yahoo API cannot be reached from the server. The app states which source it used. |
| `.streamlit/config.toml` | Colour theme of the app |

## Run locally

Requires Python 3.10 or newer.

```bash
git clone https://github.com/jangoldener-star/groupaa-trend-filter.git
cd groupaa-trend-filter
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The app opens at http://localhost:8501. No API key is needed; internet access is used for the Yahoo Finance API.

## Method (same as notebook)

* Monthly data from the Yahoo Finance chart API. Signal: raw month-end close of SPY. Returns: dividend-adjusted closes (total returns). No forward-filling.
* The signal observed at the close of month *t* sets the holding for month *t+1* (no look-ahead). The portfolio holds SHY until the first full moving average exists.
* A switch trades 200% of the portfolio value (sell 100%, buy 100%); costs are charged per dollar traded.
* Risk-free rate = 3-month T-bill yield known at the previous month-end ÷ 12. Annualized average return = mean monthly return × 12; volatility = st. dev. × √12; Sharpe = mean excess return / st. dev. × √12; beta = cov/var on monthly returns (not annualized); alpha = 12 × [excess return − beta × SPY excess return]; information ratio = annualized active return / tracking error.

## AI use

The app was built with AI coding assistance: OpenAI Codex for the first version and Claude (Anthropic) for the current version (structure, charts, layout; T-bill base case in the final revision). The group reviewed the code, checked that the base case and the 0% option reproduce the notebook and prospectus figures, and tested every control.

Historical results are not a forecast and not investment advice.
