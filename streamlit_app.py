"""Streamlit app for the 10-month trend filter (Group AA, 2270 Financial Modeling, Nova SBE).

Run locally:  pip install -r requirements.txt  &&  streamlit run streamlit_app.py
"""
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import streamlit as st

import trend_filter as tf

st.set_page_config(page_title="10-Month Trend Filter | Group AA", layout="wide")

STRAT_COLOR, SPY_COLOR, SHADE = "#1d5c63", "#b07c36", "#e4ecea"


@st.cache_data(ttl=24 * 3600, show_spinner="Retrieving monthly prices…")
def get_data():
    return tf.load_prices()


def pct(v):
    return "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{0.0 if abs(v) < 5e-7 else v:.2%}"


def num(v):
    return "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.2f}"


# ---------------- Sidebar: assumptions the user can change ----------------
st.sidebar.header("Assumptions")
lookback = st.sidebar.slider("Moving-average lookback (months)", 6, 12, tf.LOOKBACK_MONTHS, 1, key="lookback",
                             help="Base case: 10 months. Shorter = faster but noisier signal.")
cost_bps = st.sidebar.slider("Transaction cost (bp per dollar traded)", 0, 20, int(tf.TRANSACTION_COST_BPS), 1, key="cost",
                             help="A full switch trades 200% of the portfolio, so 5 bp = 0.10% per switch.")
rf_choice = st.sidebar.radio("Risk-free rate for Sharpe ratio and alpha",
                             ["0% p.a. (base case)", "3-month T-bill yield (^IRX)"], key="rf")
if st.sidebar.button("Reset to prospectus base case"):
    st.session_state.clear()
    st.rerun()
st.sidebar.caption("Sample: Jul 2002 – Oct 2026 prices (fixed, as in the notebook).")

# ---------------- Calculation (same functions as the notebook) ----------------
try:
    raw_close, adjusted_close, tbill_yield, source = get_data()
except Exception as exc:  # should not happen: snapshot fallback is in the repository
    st.error(f"Data could not be loaded: {exc}")
    st.stop()

results = tf.trend_filter_backtest(raw_close, adjusted_close, tf.GROWTH_ASSET, tf.DEFENSIVE_ASSET,
                                   lookback, float(cost_bps))
strategy_r, spy_r = results["portfolio_return"], results["benchmark_return"]
rf = tf.RISK_FREE_RATE_ANNUAL if rf_choice.startswith("0%") else tf.tbill_monthly_rate(tbill_yield, results.index)
m_s = tf.performance_metrics(strategy_r, spy_r, rf)
m_b = tf.performance_metrics(spy_r, spy_r, rf)
is_base = lookback == tf.LOOKBACK_MONTHS and cost_bps == tf.TRANSACTION_COST_BPS and rf_choice.startswith("0%")

# ---------------- Header ----------------
st.caption("2270 FINANCIAL MODELING · NOVA SBE · GROUP AA")
st.title("10-Month Trend Filter: SPY / SHY")
st.write("At each month-end, hold **SPY** for the next month if its price is above its average of the last "
         f"*n* month-end prices; otherwise hold **SHY** (1–3 year U.S. Treasuries). Benchmark: SPY buy-and-hold. "
         "Change the assumptions in the sidebar to see how performance and the benchmark comparison respond.")
if is_base:
    st.success("Base-case settings: all figures equal Table 1 of the prospectus and Section 4 of the notebook.")
else:
    st.info(f"Scenario: {lookback}-month lookback, {cost_bps} bp costs, risk-free rate = {rf_choice}. "
            "Prospectus base case: 10 months, 5 bp, 0%.")

# ---------------- Key figures ----------------
c = st.columns(4)
c[0].metric("CAGR", pct(m_s["cagr"]), f"{(m_s['cagr'] - m_b['cagr']) * 100:+.2f} pp vs SPY")
c[1].metric("Volatility", pct(m_s["volatility"]), f"{(m_s['volatility'] - m_b['volatility']) * 100:+.2f} pp vs SPY",
            delta_color="inverse")
c[2].metric("Maximum drawdown", pct(m_s["max_drawdown"]),
            f"{(m_s['max_drawdown'] - m_b['max_drawdown']) * 100:+.2f} pp vs SPY")
c[3].metric("Sharpe ratio", num(m_s["sharpe"]), f"{m_s['sharpe'] - m_b['sharpe']:+.2f} vs SPY")

left, right = st.columns([1.7, 1])
with left:
    base_date = results.index[0] - pd.offsets.MonthEnd(1)
    w_s, w_b = tf.wealth_index(strategy_r, base_date), tf.wealth_index(spy_r, base_date)
    fig, ax = plt.subplots(figsize=(9, 4.4), constrained_layout=True)
    for month in results.index[results["growth_weight"] == 0]:
        ax.axvspan(month - pd.offsets.MonthEnd(1), month, color=SHADE, lw=0, zorder=0)
    ax.plot(w_s, color=STRAT_COLOR, lw=2.0, label=f"{lookback}-month trend filter")
    ax.plot(w_b, color=SPY_COLOR, lw=1.6, label="SPY buy-and-hold (benchmark)")
    ax.set_title("Cumulative performance (growth of 1.0, net of costs)", loc="left", fontsize=12, weight="bold")
    ax.set_ylabel(f"Value of 1.0 invested {base_date:%b %Y}")
    ax.set_xlabel("Month-end")
    ax.grid(axis="y", color="#d9e0df", lw=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    ax.text(0.99, 0.02, "Shaded: months held in SHY", transform=ax.transAxes, ha="right", fontsize=8, color="#555")
    st.pyplot(fig)
    plt.close(fig)

with right:
    rows = [
        ("Annualized average return", pct(m_s["annualized_average_return"]), pct(m_b["annualized_average_return"])),
        ("CAGR", pct(m_s["cagr"]), pct(m_b["cagr"])),
        ("Volatility (annualized)", pct(m_s["volatility"]), pct(m_b["volatility"])),
        ("Sharpe ratio", num(m_s["sharpe"]), num(m_b["sharpe"])),
        ("CAPM alpha (annualized)", pct(m_s["alpha"]), pct(m_b["alpha"])),
        ("Beta (monthly, not annualized)", num(m_s["beta"]), num(m_b["beta"])),
        ("Tracking error (annualized)", pct(m_s["tracking_error"]), "n/a"),
        ("Information ratio", num(m_s["information_ratio"]), "n/a"),
        ("Maximum drawdown", pct(m_s["max_drawdown"]), pct(m_b["max_drawdown"])),
        ("Growth of 1.0", num(m_s["growth_of_1"]), num(m_b["growth_of_1"])),
    ]
    st.subheader("Performance measures")
    st.dataframe(pd.DataFrame(rows, columns=["Measure", "Trend filter", "SPY"]), hide_index=True,
                 width="stretch")
    switches = int((results["turnover"] > 0).sum())
    st.caption(f"{results.index[0]:%b %Y} – {results.index[-1]:%b %Y}, {len(results)} monthly returns · "
               f"{switches} switches · {results['growth_weight'].mean():.1%} of months in SPY · "
               f"risk-free rate: {rf_choice}")

# ---------------- Drawdown ----------------
st.subheader("Drawdown from previous peak")
_, dd_s = tf.max_drawdown(strategy_r)
_, dd_b = tf.max_drawdown(spy_r)
fig, ax = plt.subplots(figsize=(12, 3.0), constrained_layout=True)
ax.plot(dd_b, color=SPY_COLOR, lw=1.3, label="SPY buy-and-hold")
ax.plot(dd_s, color=STRAT_COLOR, lw=1.6, label=f"{lookback}-month trend filter")
ax.yaxis.set_major_formatter(mticker.PercentFormatter(1.0, decimals=0))
ax.set_ylabel("Decline from peak")
ax.grid(axis="y", color="#d9e0df", lw=0.7)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="lower left")
st.pyplot(fig)
plt.close(fig)

# ---------------- Calendar years ----------------
with st.expander("Calendar-year returns"):
    cal = pd.DataFrame({
        "Trend filter": strategy_r.groupby(strategy_r.index.year).apply(lambda r: (1 + r).prod() - 1),
        "SPY": spy_r.groupby(spy_r.index.year).apply(lambda r: (1 + r).prod() - 1),
        "Months in SPY": results["growth_weight"].groupby(results.index.year).sum().astype(int),
    })
    cal["Difference"] = cal["Trend filter"] - cal["SPY"]
    st.dataframe(cal.style.format({"Trend filter": "{:.2%}", "SPY": "{:.2%}", "Difference": "{:+.2%}"}),
                 width="stretch")
    st.caption("2003 starts in the first evaluated month; the last year ends in October 2026.")

with st.expander("Method, data and disclosure"):
    st.markdown(f"""
- **Data:** {source}. Monthly bars, Jul 2002 – Oct 2026. Signal uses the raw month-end close of SPY; returns use
  dividend-adjusted closes (total returns). No forward-filling.
- **Timing:** the signal observed at the close of month *t* sets the holding for month *t+1* (no look-ahead).
  Before the first full moving average exists the portfolio holds SHY.
- **Costs:** a switch trades 200% of NAV; the cost per dollar traded is set in the sidebar.
- **Conventions:** annualized average = mean × 12; volatility = st. dev. × √12; beta from monthly returns, not
  annualized; alpha = 12 × [excess return − beta × SPY excess return]; information ratio = annualized active return /
  tracking error. T-bill option: ^IRX yield at the previous month-end ÷ 12.
- **Consistency:** the calculation functions in `trend_filter.py` are identical to the submitted notebook.
- **AI use:** the app was built with AI coding assistance (see repository README); the group reviewed and tested it.
- Historical results are not a forecast and not investment advice.
""")
st.caption("Group AA: Sem Van Rijthoven · Jan Goldener · Gérard Sigg · Jonas Fischer · "
           "Madalena Marreiros dos Santos · Marta Pereira")
