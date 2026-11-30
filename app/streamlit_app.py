"""Interactive dashboard for the 10-month trend-filter group project."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from financial_modeling.data import fetch_yahoo_monthly_prices, inspect_price_panel  # noqa: E402
from financial_modeling.metrics import maximum_drawdown, performance_metrics  # noqa: E402
from financial_modeling.portfolio import cumulative_performance  # noqa: E402
from financial_modeling.signals import moving_average_backtest  # noqa: E402
from financial_modeling.strategy_config import STRATEGY_CONFIG as CONFIG  # noqa: E402

st.set_page_config(page_title="Trend Filter | 2270 Financial Modeling", page_icon="◒", layout="wide")
st.markdown(
    """
    <style>
      .block-container {max-width: 1240px; padding-top: 2rem; padding-bottom: 3rem;}
      h1, h2, h3 {color: #193b40;}
      [data-testid="stMetric"] {background: #f2f6f5; border: 1px solid #dce7e4;
        padding: 14px 16px; border-radius: 10px;}
      .eyebrow {color:#537173; font-size:0.8rem; font-weight:700; letter-spacing:.12em;}
      .note {background:#f7f4eb; padding:14px 18px; border-left:4px solid #c39a50;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=3600, show_spinner=False)
def _load_prices(start: str, end: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw, adjusted = fetch_yahoo_monthly_prices(CONFIG["tickers"], start, end)
    return raw, adjusted, {
        "source": "Yahoo Finance public chart endpoint",
        "raw_close": inspect_price_panel(raw),
        "adjusted_close": inspect_price_panel(adjusted),
        "calendar_month_end_labels": True,
        "forward_filling_used": False,
    }


st.markdown('<div class="eyebrow">2270 FINANCIAL MODELING · GROUP PROJECT</div>', unsafe_allow_html=True)
st.title(CONFIG["strategy_name"])
st.write(CONFIG["strategy_description"])
st.markdown(
    '<div class="note"><b>Group review:</b> Verify the source terms, calculations, assumptions, and conclusions '
    'before using this work in a submission.</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Explore the rule")
    lookback = st.slider(
        "Moving-average lookback (months)", 6, 12,
        value=int(CONFIG["lookback_months"]), step=1,
        help="The proposed base case is 10 months. Other values are sensitivity checks, not an optimization.",
    )
    cost_bps = st.slider(
        "Trading cost (basis points per dollar traded)", 0, 20,
        value=int(CONFIG["transaction_cost_bps"]), step=1,
        help="A full SPY/SHY switch trades 200% of portfolio value, so 5 bps costs 10 bps per switch.",
    )
    st.caption(
        f"Data window: {CONFIG['start_date']} to {CONFIG['end_date']} · "
        f"First strategy return: {CONFIG['evaluation_start_date']}"
    )

try:
    with st.spinner("Retrieving monthly prices and calculating the selected scenario…"):
        raw_close, adjusted_close, audit = _load_prices(CONFIG["start_date"], CONFIG["end_date"])
        results = moving_average_backtest(
            raw_close, adjusted_close,
            growth_asset=CONFIG["growth_asset"],
            defensive_asset=CONFIG["defensive_asset"],
            lookback_months=lookback,
            transaction_cost_bps=float(cost_bps),
        )
        metrics = performance_metrics(
            results["portfolio_return"], results["benchmark_return"],
            periods_per_year=int(CONFIG["periods_per_year"]),
            risk_free_rate_annual=float(CONFIG["risk_free_rate_annual"]),
        )
        base_date = results.index[0] - pd.offsets.MonthEnd(1)
        strategy_wealth = cumulative_performance(results["portfolio_return"], base_date)
        benchmark_wealth = cumulative_performance(results["benchmark_return"], base_date)
        strategy_drawdown = strategy_wealth / strategy_wealth.cummax() - 1.0
except Exception as exc:
    st.error(
        "The dashboard could not retrieve or calculate this scenario. The public data endpoint may be unavailable, "
        "or the returned history may be incomplete."
    )
    st.caption(f"Details: {type(exc).__name__}")
    st.stop()

st.caption(
    f"Signal lookback: {lookback} months · Cost: {cost_bps} bps per traded dollar · "
    f"Return sample: {results.index[0].date()} to {results.index[-1].date()} · "
    f"{int(metrics['observations'])} monthly observations"
)

left, right = st.columns([1.65, 1])
with left:
    st.subheader("Growth of one dollar")
    fig, ax = plt.subplots(figsize=(10, 5.4), constrained_layout=True)
    ax.plot(strategy_wealth.index, strategy_wealth, label=CONFIG["strategy_name"], color="#1d6265", linewidth=2.2)
    ax.plot(benchmark_wealth.index, benchmark_wealth, label="SPY buy-and-hold", color="#ba8840", linewidth=1.8)
    ax.set_ylabel("Portfolio value (USD, starting at 1)")
    ax.grid(axis="y", color="#d9e1df", linewidth=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    st.pyplot(fig, width="stretch")
    plt.close(fig)
with right:
    st.subheader("Portfolio at a glance")
    st.write(f"**Investor:** {CONFIG['target_clientele']}")
    st.write(f"**Objective:** {CONFIG['investment_objective']}")
    st.write("**Rule:** SPY when its month-end raw close is above its trailing average; otherwise SHY.")
    st.write("**Benchmark:** SPY buy-and-hold")
    st.write("**Decision timing:** each month-end signal is used for the following month.")
    st.write("**Base risk-free assumption:** 0% annual")

st.subheader("Performance measures")
cols = st.columns(5)
cols[0].metric("Annualized average", f"{metrics['annualized_average_return']:.1%}")
cols[1].metric("CAGR", f"{metrics['cagr']:.1%}")
cols[2].metric("Annualized volatility", f"{metrics['annualized_volatility']:.1%}")
cols[3].metric("Sharpe ratio", f"{metrics['sharpe_ratio']:.2f}")
cols[4].metric("Maximum drawdown", f"{maximum_drawdown(results['portfolio_return']):.1%}")
metric_rows = [
    ("CAPM alpha (annualized)", metrics["alpha_annualized"], "Annualized periodic intercept vs SPY"),
    ("Information ratio (annualized)", metrics["information_ratio"], "Annualized active return per unit of tracking error"),
    ("Beta (not annualized)", metrics["beta_unannualized"], "Periodic sensitivity to SPY; deliberately not annualized"),
]
metric_table = pd.DataFrame(metric_rows, columns=["Measure", "Value", "Interpretation guide"])
metric_table["Value"] = metric_table["Value"].map(lambda value: f"{value:.2f}")
st.dataframe(metric_table, hide_index=True, width="stretch")

st.subheader("Drawdown path")
draw_fig, draw_ax = plt.subplots(figsize=(10, 3.1), constrained_layout=True)
draw_ax.fill_between(strategy_drawdown.index, strategy_drawdown, 0, color="#c66d55", alpha=0.35)
draw_ax.plot(strategy_drawdown.index, strategy_drawdown, color="#9f4939", linewidth=1.1)
draw_ax.set_ylabel("From prior peak")
draw_ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, _: f"{value:.0%}"))
draw_ax.grid(axis="y", color="#e1e5e3", linewidth=0.7)
draw_ax.spines[["top", "right"]].set_visible(False)
st.pyplot(draw_fig, width="stretch")
plt.close(draw_fig)

st.subheader("Allocation and recent signals")
allocation = results[["growth_weight"]].rename(columns={"growth_weight": "SPY weight"}).copy()
allocation["SHY weight"] = 1.0 - allocation["SPY weight"]
st.area_chart(allocation, y=["SPY weight", "SHY weight"], width="stretch")
recent = results[
    ["moving_average", "signal_at_prior_month_end", "growth_weight", "gross_turnover",
     "transaction_cost_fraction", "portfolio_return"]
].tail(12)
st.dataframe(
    recent.style.format(
        {
            "moving_average": "USD {:,.2f}",
            "growth_weight": "{:.0%}",
            "gross_turnover": "{:.0%}",
            "transaction_cost_fraction": "{:.3%}",
            "portfolio_return": "{:.2%}",
        }
    ),
    width="stretch",
)
st.download_button(
    "Download monthly backtest table",
    data=results.to_csv(index_label="month_end").encode("utf-8"),
    file_name="trend_filter_monthly_results.csv",
    mime="text/csv",
)

with st.expander("Method, data and risks"):
    st.markdown(
        """
        - Monthly total returns use adjusted closes; the signal uses raw closes.
        - The first complete moving-average signal is applied to the following month.
        - A full switch between SPY and SHY counts as 200% gross traded notional.
        - The risk-free assumption is 0% annual. ETF expenses are reflected in adjusted returns.
        - SHY is a short Treasury bond ETF, not cash; it can lose value. The strategy can whipsaw, miss rebounds, and underperform.
        - This two-ETF test is concentrated in US large-cap equities and does not remove survivorship or vendor-revision bias.
        - The chart API has no stable public contract. Check Yahoo's data-use terms before public deployment.
        """
    )
    st.json(audit)
    st.markdown(
        "Research references: [Faber's paper](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461), "
        "[SPY fund page](https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-500-etf-trust-spy), "
        "[SHY fund page](https://www.ishares.com/us/products/239452/ishares-1-3-year-treasury-bond-etf), "
        "[Yahoo SPY history](https://finance.yahoo.com/quote/SPY/history/)."
    )

st.caption(
    "AI-use disclosure: OpenAI Codex assisted with strategy drafting, code, calculations, and interface design. "
    "The group must independently review the assumptions, source terms, results, and conclusions."
)
