"""Interactive app for the trend-filter strategy (2270 Financial Modeling, NOVA SBE).

All calculations come from the shared modules in src/financial_modeling, the same
code the notebook uses. This file only handles inputs, layout and charts.
"""

from __future__ import annotations

import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from financial_modeling.data import fetch_yahoo_monthly_prices  # noqa: E402
from financial_modeling.metrics import maximum_drawdown, performance_metrics  # noqa: E402
from financial_modeling.portfolio import cumulative_performance  # noqa: E402
from financial_modeling.signals import moving_average_backtest  # noqa: E402
from financial_modeling.strategy_config import STRATEGY_CONFIG as CONFIG  # noqa: E402

REPO_URL = "https://github.com/jangoldener-star/groupaa-trend-filter"
BASE_LOOKBACK = int(CONFIG["lookback_months"])
BASE_COST = int(CONFIG["transaction_cost_bps"])
PPY = int(CONFIG["periods_per_year"])
RF = float(CONFIG["risk_free_rate_annual"])
TEAL = "#1d6265"
GOLD = "#b5852f"
RED = "#b4533f"

st.set_page_config(
    page_title="Trend Filter vs SPY | 2270 Financial Modeling",
    page_icon="📈",
    layout="wide",
)

st.markdown(
    f"""
    <style>
      .block-container {{max-width: 1200px; padding-top: 3.2rem; padding-bottom: 3rem;}}
      h1 {{color: #16363a; font-size: 2.3rem !important; line-height: 1.15 !important; margin-bottom: .2rem;}}
      h2, h3 {{color: #16363a;}}
      .eyebrow {{color: #5a7a7c; font-size: .78rem; font-weight: 700; letter-spacing: .14em;
                text-transform: uppercase; margin-bottom: .35rem;}}
      .lede {{color: #3d4f51; font-size: 1.05rem; max-width: 60rem; margin-bottom: .6rem;}}
      .pill {{display: inline-block; padding: 3px 11px; border-radius: 999px; font-size: .8rem;
             font-weight: 600; margin-right: 6px;}}
      .pill-base {{background: #e3efed; color: {TEAL};}}
      .pill-scen {{background: #f6ecd9; color: #8a5f12;}}
      .pill-info {{background: #eef0f1; color: #4a5658;}}
      [data-testid="stMetric"] {{background: #f6f9f8; border: 1px solid #dfe8e6; border-radius: 12px;
                                padding: 14px 16px;}}
      [data-testid="stMetricLabel"] p {{font-size: .85rem; color: #4f6466;}}
      .takeaway {{background: #f4f8f7; border-left: 4px solid {TEAL}; padding: 14px 18px;
                 border-radius: 0 10px 10px 0; margin: .4rem 0 1rem 0;}}
      .takeaway p {{margin: 0 0 .35rem 0;}}
      .small {{color: #6b7a7c; font-size: .82rem;}}
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- data and calculations
@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_prices(start: str, end: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Monthly raw and adjusted closes from the Yahoo Finance chart API (same function as the notebook)."""
    return fetch_yahoo_monthly_prices(CONFIG["tickers"], start, end)


@st.cache_data(show_spinner=False)
def run_scenario(lookback: int, cost_bps: int, start: str, end: str) -> dict:
    """Backtest one scenario with the shared notebook code and collect every reported number."""
    raw, adjusted = load_prices(start, end)
    res = moving_average_backtest(
        raw,
        adjusted,
        growth_asset=CONFIG["growth_asset"],
        defensive_asset=CONFIG["defensive_asset"],
        lookback_months=lookback,
        transaction_cost_bps=float(cost_bps),
    )
    strat, bench = res["portfolio_return"], res["benchmark_return"]
    m_s = performance_metrics(strat, bench, periods_per_year=PPY, risk_free_rate_annual=RF)
    m_b = performance_metrics(bench, bench, periods_per_year=PPY, risk_free_rate_annual=RF)
    base_date = res.index[0] - pd.offsets.MonthEnd(1)
    w_s = cumulative_performance(strat, base_date)
    w_b = cumulative_performance(bench, base_date)
    switches = int((res["gross_turnover"] > 0).sum())
    return {
        "results": res,
        "m_s": m_s,
        "m_b": m_b,
        "w_s": w_s,
        "w_b": w_b,
        "mdd_s": maximum_drawdown(strat),
        "mdd_b": maximum_drawdown(bench),
        "switches": switches,
        "share_spy": float(res["growth_weight"].mean()),
        "start": res.index[0],
        "end": res.index[-1],
        "n": int(m_s["observations"]),
    }


def pct(x: float, d: int = 2) -> str:
    return f"{x * 100:.{d}f}%"


def pp(x: float) -> str:
    return f"{x * 100:+.2f} pp"


# --------------------------------------------------------------------------- sidebar inputs
if "lookback" not in st.session_state:
    st.session_state.lookback = BASE_LOOKBACK
    st.session_state.cost = BASE_COST


def reset_base() -> None:
    st.session_state.lookback = BASE_LOOKBACK
    st.session_state.cost = BASE_COST


with st.sidebar:
    st.markdown("### Change the assumptions")
    lookback = st.slider(
        "Moving-average lookback (months)",
        min_value=6,
        max_value=12,
        step=1,
        key="lookback",
        help="Number of past month-end closes in the moving average. 10 months is the pre-specified base case.",
    )
    cost_bps = st.slider(
        "Trading cost (bps per dollar traded)",
        min_value=0,
        max_value=20,
        step=1,
        key="cost",
        help="A full switch between SPY and SHY trades 200% of the portfolio, so 5 bps costs 0.10% per switch.",
    )
    st.button("Reset to base case (10 months, 5 bps)", on_click=reset_base, width="stretch")
    st.divider()
    st.markdown(
        f"""
        <div class="small">
        <b>Fixed in all scenarios</b><br>
        Assets: SPY (S&amp;P 500 ETF) and SHY (1–3y US Treasury ETF)<br>
        Benchmark: SPY buy-and-hold<br>
        Data: monthly, {CONFIG['start_date']} to {CONFIG['end_date']}<br>
        Risk-free rate: {RF:.0%} p.a.<br><br>
        Other lookbacks are sensitivity checks, not an optimization. Shorter lookbacks start earlier
        because their first signal is available sooner.
        </div>
        """,
        unsafe_allow_html=True,
    )

is_base = lookback == BASE_LOOKBACK and cost_bps == BASE_COST

# --------------------------------------------------------------------------- run
try:
    with st.spinner("Loading monthly prices and running the backtest…"):
        sc = run_scenario(lookback, cost_bps, CONFIG["start_date"], CONFIG["end_date"])
        base = sc if is_base else run_scenario(BASE_LOOKBACK, BASE_COST, CONFIG["start_date"], CONFIG["end_date"])
except Exception as exc:  # pragma: no cover - shown only if the data API fails
    st.error(
        "The app could not load the price data from Yahoo Finance right now. "
        "Please reload the page in a minute."
    )
    st.caption(f"Technical detail: {type(exc).__name__}")
    st.stop()

m_s, m_b = sc["m_s"], sc["m_b"]

# --------------------------------------------------------------------------- header
st.markdown('<div class="eyebrow">2270 Financial Modeling · NOVA SBE · Group project app</div>', unsafe_allow_html=True)
st.title(f"{lookback}-Month Trend Filter vs. S&P 500")
st.markdown(
    f'<div class="lede">Each month-end, the portfolio holds <b>100% SPY</b> if SPY closes above its '
    f"<b>{lookback}-month</b> moving average, otherwise <b>100% SHY</b> (short-term US Treasuries). "
    f"The signal is used for the following month only, so no decision uses future information.</div>",
    unsafe_allow_html=True,
)
status = (
    '<span class="pill pill-base">Base case of the prospectus</span>'
    if is_base
    else f'<span class="pill pill-scen">Scenario: {lookback} months, {cost_bps} bps (base: 10 months, 5 bps)</span>'
)
st.markdown(
    status
    + f'<span class="pill pill-info">{sc["start"]:%b %Y} – {sc["end"]:%b %Y} · {sc["n"]} monthly returns</span>'
    + f'<span class="pill pill-info">Benchmark: SPY buy-and-hold</span>',
    unsafe_allow_html=True,
)
st.write("")

# --------------------------------------------------------------------------- headline metrics
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric(
    "CAGR", pct(m_s["cagr"]), f"{pp(m_s['cagr'] - m_b['cagr'])} vs SPY"
)
c2.metric(
    "Volatility (ann.)",
    pct(m_s["annualized_volatility"]),
    f"{pp(m_s['annualized_volatility'] - m_b['annualized_volatility'])} vs SPY",
    delta_color="inverse",
)
c3.metric("Sharpe ratio", f"{m_s['sharpe_ratio']:.2f}", f"{m_s['sharpe_ratio'] - m_b['sharpe_ratio']:+.2f} vs SPY")
c4.metric("Max drawdown", pct(sc["mdd_s"]), f"{pp(sc['mdd_s'] - sc['mdd_b'])} vs SPY")
c5.metric("Beta to SPY (SPY = 1)", f"{m_s['beta_unannualized']:.2f}", "not annualized", delta_color="off", delta_arrow="off")

# --------------------------------------------------------------------------- takeaway
end_s, end_b = float(sc["w_s"].iloc[-1]), float(sc["w_b"].iloc[-1])
lines = [
    f"<b>Return:</b> $1 grew to <b>${end_s:.2f}</b> with the trend filter and <b>${end_b:.2f}</b> in SPY "
    f"(CAGR {pct(m_s['cagr'])} vs {pct(m_b['cagr'])}).",
    f"<b>Risk:</b> volatility {pct(m_s['annualized_volatility'])} vs {pct(m_b['annualized_volatility'])}, "
    f"worst drawdown {pct(sc['mdd_s'])} vs {pct(sc['mdd_b'])}, beta {m_s['beta_unannualized']:.2f}.",
    f"<b>Trading:</b> invested in SPY {sc['share_spy']:.0%} of months, {sc['switches']} switches in total.",
]
if not is_base:
    lines.append(
        f"<b>Versus the base case:</b> CAGR {pp(m_s['cagr'] - base['m_s']['cagr'])}, "
        f"Sharpe {m_s['sharpe_ratio'] - base['m_s']['sharpe_ratio']:+.2f}, "
        f"max drawdown {pp(sc['mdd_s'] - base['mdd_s'])}. Picking the best lookback after seeing these "
        "results would be data mining, so the prospectus keeps 10 months."
    )
st.markdown('<div class="takeaway">' + "".join(f"<p>{l}</p>" for l in lines) + "</div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- tabs
tab_perf, tab_measures, tab_alloc, tab_method = st.tabs(
    ["Performance", "All measures", "Allocation & signals", "Method, risks & sources"]
)

with tab_perf:
    wealth = pd.DataFrame(
        {f"{lookback}-month trend filter": sc["w_s"], "SPY buy-and-hold": sc["w_b"]}
    ).rename_axis("Date").reset_index()
    wealth_long = wealth.melt("Date", var_name="Portfolio", value_name="Value of $1")
    log_scale = st.toggle("Log scale", value=False, help="A log scale shows equal percentage moves as equal distances.")
    colors = alt.Scale(domain=[f"{lookback}-month trend filter", "SPY buy-and-hold"], range=[TEAL, GOLD])
    growth = (
        alt.Chart(wealth_long, title="Growth of $1 (both portfolios start at 1)")
        .mark_line(strokeWidth=2.2)
        .encode(
            x=alt.X("Date:T", title=None),
            y=alt.Y("Value of $1:Q", scale=alt.Scale(type="log" if log_scale else "linear"), title="Value of $1"),
            color=alt.Color("Portfolio:N", scale=colors, legend=alt.Legend(orient="top-left", title=None)),
            tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Portfolio:N", alt.Tooltip("Value of $1:Q", format=".2f")],
        )
        .properties(height=380)
    )
    st.altair_chart(growth, width="stretch")

    dd = pd.DataFrame(
        {
            f"{lookback}-month trend filter": sc["w_s"] / sc["w_s"].cummax() - 1.0,
            "SPY buy-and-hold": sc["w_b"] / sc["w_b"].cummax() - 1.0,
        }
    ).rename_axis("Date").reset_index().melt("Date", var_name="Portfolio", value_name="Drawdown")
    dd_chart = (
        alt.Chart(dd, title="Drawdown: loss from the previous peak")
        .mark_area(opacity=0.35, line={"strokeWidth": 1.2})
        .encode(
            x=alt.X("Date:T", title=None),
            y=alt.Y("Drawdown:Q", axis=alt.Axis(format="%"), title=None, stack=None),
            color=alt.Color("Portfolio:N", scale=colors, legend=alt.Legend(orient="bottom-left", title=None)),
            tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Portfolio:N", alt.Tooltip("Drawdown:Q", format=".1%")],
        )
        .properties(height=240)
    )
    st.altair_chart(dd_chart, width="stretch")

    years = sc["results"][["portfolio_return", "benchmark_return"]].groupby(sc["results"].index.year).apply(
        lambda r: (1.0 + r).prod() - 1.0
    )
    years.columns = ["Trend filter", "SPY"]
    yl = years.rename_axis("Year").reset_index().melt("Year", var_name="Portfolio", value_name="Return")
    yl["Year"] = yl["Year"].astype(str)
    year_chart = (
        alt.Chart(yl, title=f"Calendar-year returns ({sc['end']:%Y} through {sc['end']:%B})")
        .mark_bar()
        .encode(
            x=alt.X("Year:N", title=None),
            xOffset="Portfolio:N",
            y=alt.Y("Return:Q", axis=alt.Axis(format="%"), title=None),
            color=alt.Color(
                "Portfolio:N", scale=alt.Scale(domain=["Trend filter", "SPY"], range=[TEAL, GOLD]),
                legend=alt.Legend(orient="top-left", title=None),
            ),
            tooltip=["Year:N", "Portfolio:N", alt.Tooltip("Return:Q", format=".1%")],
        )
        .properties(height=260)
    )
    st.altair_chart(year_chart, width="stretch")

with tab_measures:
    st.markdown(
        f"Same monthly sample for both portfolios ({sc['n']} returns). Annualized with {PPY} periods per year; "
        f"risk-free rate {RF:.0%}; **beta is not annualized**. Alpha and beta come from regressing the "
        "strategy's monthly returns on SPY's."
    )
    nan = float("nan")
    rows = [
        ("Annualized average return", m_s["annualized_average_return"], m_b["annualized_average_return"], "pct",
         "Average monthly return × 12."),
        ("CAGR", m_s["cagr"], m_b["cagr"], "pct", "Compounded growth per year; what an investor actually earned."),
        ("Volatility (annualized)", m_s["annualized_volatility"], m_b["annualized_volatility"], "pct",
         "Monthly standard deviation × √12. Lower = smoother ride."),
        ("Sharpe ratio", m_s["sharpe_ratio"], m_b["sharpe_ratio"], "num",
         "Excess return per unit of volatility. Higher = better risk-adjusted return."),
        ("Alpha (annualized)", m_s["alpha_annualized"], 0.0, "pct",
         "Return not explained by SPY exposure (CAPM intercept × 12). Includes SHY's yield because rf = 0%."),
        ("Information ratio", m_s["information_ratio"], nan, "num",
         "Average return vs SPY per unit of tracking error. Negative = lagged SPY on average."),
        ("Beta (not annualized)", m_s["beta_unannualized"], 1.0, "num",
         "Sensitivity to SPY. 0.5 means roughly half of SPY's monthly moves."),
        ("Maximum drawdown", sc["mdd_s"], sc["mdd_b"], "pct", "Worst fall from a previous peak."),
        ("Value of $1 at the end", end_s, end_b, "usd", "Ending wealth of $1 invested at the start."),
    ]

    def fmt(v: float, kind: str) -> str:
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return "–"
        return {"pct": pct(v), "num": f"{v:.2f}", "usd": f"${v:.2f}"}[kind]

    table = pd.DataFrame(
        [
            {
                "Measure": name,
                f"{lookback}-month trend filter": fmt(s, kind),
                "SPY buy-and-hold": fmt(b, kind),
                "What it means": note,
            }
            for name, s, b, kind, note in rows
        ]
    )
    st.dataframe(table, hide_index=True, width="stretch")

    st.markdown("##### Sensitivity grid (same code, all 9 scenarios of the prospectus)")
    grid = []
    for lb in (6, 10, 12):
        for c in (0, 5, 20):
            r = run_scenario(lb, c, CONFIG["start_date"], CONFIG["end_date"])
            grid.append(
                {
                    "Lookback (months)": lb,
                    "Cost (bps)": c,
                    "CAGR": pct(r["m_s"]["cagr"]),
                    "Volatility": pct(r["m_s"]["annualized_volatility"]),
                    "Sharpe": f"{r['m_s']['sharpe_ratio']:.2f}",
                    "Max drawdown": pct(r["mdd_s"]),
                    "Selected": "◀ selected" if (lb == lookback and c == cost_bps) else "",
                }
            )
    st.dataframe(pd.DataFrame(grid), hide_index=True, width="stretch")

with tab_alloc:
    res = sc["results"]
    alloc = pd.DataFrame({"Date": res.index, "SPY": res["growth_weight"], "SHY": 1.0 - res["growth_weight"]})
    alloc_long = alloc.melt("Date", var_name="Asset", value_name="Weight")
    alloc_chart = (
        alt.Chart(alloc_long, title="Portfolio weight each month")
        .mark_area(interpolate="step-after")
        .encode(
            x=alt.X("Date:T", title=None),
            y=alt.Y("Weight:Q", axis=alt.Axis(format="%"), title=None),
            color=alt.Color("Asset:N", scale=alt.Scale(domain=["SPY", "SHY"], range=[TEAL, "#c9d6d4"]),
                            legend=alt.Legend(orient="top-left", title=None)),
            tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Asset:N", alt.Tooltip("Weight:Q", format=".0%")],
        )
        .properties(height=220)
    )
    st.altair_chart(alloc_chart, width="stretch")

    st.markdown("##### Last 12 months")
    last = res.tail(12)
    recent = pd.DataFrame(
        {
            "Month": last.index.strftime("%b %Y"),
            "Signal from prior month-end": np.where(last["signal_at_prior_month_end"], "Above MA → SPY", "Below MA → SHY"),
            f"SPY {lookback}-month MA": last["moving_average"].map(lambda v: f"${v:,.2f}"),
            "Held": np.where(last["growth_weight"] > 0.5, "SPY", "SHY"),
            "Trading cost": last["transaction_cost_fraction"].map(lambda v: "–" if v == 0 else f"{v:.2%}"),
            "Strategy return": last["portfolio_return"].map(lambda v: f"{v:+.2%}"),
            "SPY return": last["benchmark_return"].map(lambda v: f"{v:+.2%}"),
        }
    )
    st.dataframe(recent, hide_index=True, width="stretch")
    st.download_button(
        "Download all monthly results (CSV)",
        data=res.to_csv(index_label="month_end").encode("utf-8"),
        file_name=f"trend_filter_{lookback}m_{cost_bps}bps_monthly.csv",
        mime="text/csv",
    )

with tab_method:
    left, right = st.columns(2)
    with left:
        st.markdown(
            f"""
            ##### Who it is for
            {CONFIG['target_clientele']} The goal is to stay invested in US equities in normal times and step
            aside into short-term Treasuries during long declines.

            ##### How it works
            - **Signal:** SPY's month-end close (not dividend-adjusted) vs. its {lookback}-month simple moving average.
            - **Allocation:** 100% SPY if the close is above the average, otherwise 100% SHY. No partial weights.
            - **Timing:** the signal at month-end *t* sets the holding for month *t+1*.
            - **Returns:** monthly total returns from adjusted closes (dividends included).
            - **Costs:** {cost_bps} bps per dollar traded; a full switch trades 200% of the portfolio.
            - **Risk-free rate:** {RF:.0%} p.a. for Sharpe and alpha, as in the course lectures.

            ##### Data
            Yahoo Finance chart API, monthly prices, {CONFIG['start_date']} to {CONFIG['end_date']}, loaded live
            each time the app starts. The same functions run in the group's notebook, so the numbers match.
            """
        )
    with right:
        st.markdown(
            """
            ##### Main risks and limitations
            - **Concentration:** one US large-cap ETF when invested.
            - **Whipsaw:** in choppy markets the rule can sell low and buy back higher (e.g. 2022).
            - **Missed rebounds:** it can sit in SHY while stocks recover quickly.
            - **SHY is not cash:** short Treasuries can lose value when rates rise.
            - **Backtest limits:** one historical path; much of the advantage came in 2008.
              Survivorship bias (two ETFs that still exist), unofficial data source, taxes and spreads not modeled.

            ##### Sources
            - Faber, *A Quantitative Approach to Tactical Asset Allocation* ([SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461))
            - [SPY fund page](https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-500-etf-trust-spy) ·
              [SHY fund page](https://www.ishares.com/us/products/239452/ishares-1-3-year-treasury-bond-etf)
            - [Yahoo Finance SPY history](https://finance.yahoo.com/quote/SPY/history/)
            """
        )
        st.markdown(f"##### Source code\n[{REPO_URL}]({REPO_URL})")

st.divider()
st.caption(
    "Educational project for 2270 Financial Modeling (NOVA SBE). Historical backtest results are not a forecast "
    "or investment advice. AI use: the app was built with AI coding assistance (OpenAI Codex, Anthropic Claude); "
    "the group checked its numbers against the notebook and an independent recalculation."
)
