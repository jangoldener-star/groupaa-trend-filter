"""Streamlit app for the trend filter (Moodle group AA, 2270 Financial Modeling, Nova SBE).

All calculations come from trend_filter.py, whose functions are identical to the submitted
notebook (2270_GroupAA_TrendFilter.ipynb). This file only handles inputs, layout and charts.

Run locally:  pip install -r requirements.txt  &&  streamlit run streamlit_app.py
"""
from __future__ import annotations

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import trend_filter as tf

REPO_URL = "https://github.com/jangoldener-star/groupaa-trend-filter"
MEMBERS = ("Sem Van Rijthoven · Jan Goldener · Gérard Sigg · Jonas Fischer · "
           "Madalena Marreiros dos Santos · Marta Pereira")
BASE_LOOKBACK = int(tf.LOOKBACK_MONTHS)
BASE_COST = int(tf.TRANSACTION_COST_BPS)
RF_ZERO, RF_TBILL = "0% p.a. (base case)", "3-month T-bill yield (^IRX)"
STRAT_COLOR, SPY_COLOR, SHY_SHADE = "#1d5c63", "#b07c36", "#e4ecea"

st.set_page_config(page_title="Trend Filter vs SPY | Group AA · 2270 Financial Modeling",
                   page_icon="📈", layout="wide")
st.markdown(
    f"""
    <style>
      .block-container {{max-width: 1200px; padding-top: 3.2rem; padding-bottom: 3rem;}}
      h1 {{color: #16363a; font-size: 2.3rem !important; line-height: 1.15 !important; margin-bottom: .2rem;}}
      h2, h3, h5 {{color: #16363a;}}
      .eyebrow {{color: #5a7a7c; font-size: .78rem; font-weight: 700; letter-spacing: .14em;
                text-transform: uppercase; margin-bottom: .35rem;}}
      .lede {{color: #3d4f51; font-size: 1.05rem; max-width: 62rem; margin-bottom: .6rem;}}
      .pill {{display: inline-block; padding: 3px 11px; border-radius: 999px; font-size: .8rem;
             font-weight: 600; margin: 0 6px 4px 0;}}
      .pill-base {{background: #e3efed; color: {STRAT_COLOR};}}
      .pill-scen {{background: #f6ecd9; color: #8a5f12;}}
      .pill-info {{background: #eef0f1; color: #4a5658;}}
      .pill-warn {{background: #fbe9e4; color: #9a3b26;}}
      [data-testid="stMetric"] {{background: #f6f9f8; border: 1px solid #dfe8e6; border-radius: 12px;
                                padding: 14px 16px;}}
      [data-testid="stMetricLabel"] p {{font-size: .85rem; color: #4f6466;}}
      [data-testid="stMetricValue"] {{font-size: clamp(1.1rem, 2.2vw, 2.1rem);}}
      .takeaway {{background: #f4f8f7; border-left: 4px solid {STRAT_COLOR}; padding: 14px 18px;
                 border-radius: 0 10px 10px 0; margin: .4rem 0 1rem 0;}}
      .takeaway p {{margin: 0 0 .35rem 0;}}
      .small {{color: #6b7a7c; font-size: .82rem;}}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------- Data and calculations (same functions as the notebook) ----------------
@st.cache_data(ttl=24 * 3600, show_spinner="Retrieving monthly prices from Yahoo Finance…")
def get_data():
    return tf.load_prices()


def risk_free(choice: str, tbill_yield: pd.Series, index: pd.DatetimeIndex):
    return tf.RISK_FREE_RATE_ANNUAL if choice == RF_ZERO else tf.tbill_monthly_rate(tbill_yield, index)


@st.cache_data(show_spinner=False)
def run_scenario(lookback: int, cost_bps: int, rf_choice: str) -> dict:
    raw_close, adjusted_close, tbill_yield, _ = get_data()
    res = tf.trend_filter_backtest(raw_close, adjusted_close, tf.GROWTH_ASSET, tf.DEFENSIVE_ASSET,
                                   lookback, float(cost_bps))
    strat, spy = res["portfolio_return"], res["benchmark_return"]
    rf = risk_free(rf_choice, tbill_yield, res.index)
    base_date = res.index[0] - pd.offsets.MonthEnd(1)
    return {
        "results": res,
        "m_s": tf.performance_metrics(strat, spy, rf),
        "m_b": tf.performance_metrics(spy, spy, rf),
        "w_s": tf.wealth_index(strat, base_date),
        "w_b": tf.wealth_index(spy, base_date),
        "dd_s": tf.max_drawdown(strat)[1],
        "dd_b": tf.max_drawdown(spy)[1],
        "switches": int((res["turnover"] > 0).sum()),
        "share_spy": float(res["growth_weight"].mean()),
        "avg_rf": None if rf_choice == RF_ZERO else float(rf.mean() * tf.PERIODS_PER_YEAR),
    }


def pct(v, d=2):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    return f"{0.0 if abs(v) < 5e-7 else v:.{d}%}"


def num(v):
    return "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.2f}"


def pp(v):
    return f"{v * 100:+.2f} pp"


# ---------------- Sidebar: the assumptions the user can change ----------------
def reset_base_case():
    st.session_state.lookback = BASE_LOOKBACK
    st.session_state.cost = BASE_COST
    st.session_state.rf = RF_ZERO


if "lookback" not in st.session_state:
    reset_base_case()

with st.sidebar:
    st.markdown("### Change the assumptions")
    lookback = st.slider("Moving-average lookback (months)", 6, 12, step=1, key="lookback",
                         help="Number of month-end prices in the average. Base case: 10 months. "
                              "Shorter = faster but noisier signal.")
    cost_bps = st.slider("Transaction cost (bp per dollar traded)", 0, 20, step=1, key="cost",
                         help="A switch sells 100% and buys 100% of the portfolio, so 5 bp = 0.10% per switch.")
    rf_choice = st.radio("Risk-free rate for Sharpe ratio and alpha", [RF_ZERO, RF_TBILL], key="rf",
                         help="T-bill option: the ^IRX yield known at the previous month-end ÷ 12 "
                              "(as in notebook Section 7). Only Sharpe and alpha depend on it.")
    st.button("Reset to prospectus base case", on_click=reset_base_case, width="stretch")
    st.divider()
    st.markdown(
        """
        <div class="small">
        <b>Fixed in every scenario</b><br>
        Assets: SPY (S&amp;P 500 ETF) or SHY (1–3 year U.S. Treasury ETF)<br>
        Benchmark: SPY buy-and-hold, same months<br>
        Prices: monthly, Jul 2002 – Oct 2026<br><br>
        Other lookbacks are robustness checks, not an optimization. A shorter lookback starts earlier
        because its first full average exists sooner.
        </div>
        """,
        unsafe_allow_html=True,
    )

# ---------------- Calculation ----------------
try:
    _, _, _, source = get_data()
    sc = run_scenario(lookback, cost_bps, rf_choice)
    is_base = lookback == BASE_LOOKBACK and cost_bps == BASE_COST and rf_choice == RF_ZERO
    base = sc if is_base else run_scenario(BASE_LOOKBACK, BASE_COST, RF_ZERO)
except Exception as exc:  # the snapshot fallback in trend_filter.py makes this very unlikely
    st.error("The price data could not be loaded right now. Please reload the page in a minute.")
    st.caption(f"Technical detail: {type(exc).__name__}: {exc}")
    st.stop()

res, m_s, m_b = sc["results"], sc["m_s"], sc["m_b"]
label_s = f"{lookback}-month trend filter"
label_b = "SPY buy-and-hold"
live = source.startswith("Yahoo")

# ---------------- Header ----------------
st.markdown('<div class="eyebrow">2270 Financial Modeling · Nova SBE · Moodle group AA</div>',
            unsafe_allow_html=True)
st.title(f"{lookback}-Month Trend Filter: SPY / SHY")
st.markdown(
    f'<div class="lede">At each month-end the portfolio holds <b>100% SPY</b> for the next month if SPY\'s '
    f"price is above its average of the last <b>{lookback}</b> month-end prices; otherwise it holds "
    f"<b>100% SHY</b> (1–3 year U.S. Treasuries). The decision uses only prices known at that month-end. "
    f"Change the assumptions in the sidebar to see how performance and the benchmark comparison respond.</div>",
    unsafe_allow_html=True,
)
if is_base:
    status = '<span class="pill pill-base">Base case: all figures equal Table 1 of the prospectus</span>'
else:
    status = (f'<span class="pill pill-scen">Scenario: {lookback} months · {cost_bps} bp · '
              f'rf = {"0%" if rf_choice == RF_ZERO else "T-bill"} '
              f'(prospectus base case: 10 months · 5 bp · rf = 0%)</span>')
st.markdown(
    status
    + f'<span class="pill pill-info">{res.index[0]:%b %Y} – {res.index[-1]:%b %Y} · {len(res)} monthly returns</span>'
    + f'<span class="pill {"pill-info" if live else "pill-warn"}">Data: {source}</span>',
    unsafe_allow_html=True,
)
st.write("")

# ---------------- Key figures ----------------
c = st.columns(5)
c[0].metric("CAGR", pct(m_s["cagr"]), f"{pp(m_s['cagr'] - m_b['cagr'])} vs SPY")
c[1].metric("Volatility (annualized)", pct(m_s["volatility"]),
            f"{pp(m_s['volatility'] - m_b['volatility'])} vs SPY", delta_color="inverse")
c[2].metric("Maximum drawdown", pct(m_s["max_drawdown"]),
            f"{pp(m_s['max_drawdown'] - m_b['max_drawdown'])} vs SPY")
c[3].metric(f"Sharpe ratio (rf = {'0%' if rf_choice == RF_ZERO else 'T-bill'})", num(m_s["sharpe"]),
            f"{m_s['sharpe'] - m_b['sharpe']:+.2f} vs SPY")
c[4].metric("Beta (not annualized)", num(m_s["beta"]),
            help="Sensitivity to SPY's monthly returns; SPY itself has a beta of 1.00.")

# ---------------- What the scenario means ----------------
lines = [
    f"<b>Return:</b> 1.0 invested in {res.index[0] - pd.offsets.MonthEnd(1):%b %Y} grew to "
    f"<b>{m_s['growth_of_1']:.2f}</b> with the trend filter and <b>{m_b['growth_of_1']:.2f}</b> in SPY "
    f"(CAGR {pct(m_s['cagr'])} vs {pct(m_b['cagr'])}).",
    f"<b>Risk:</b> volatility {pct(m_s['volatility'])} vs {pct(m_b['volatility'])}, worst drawdown "
    f"{pct(m_s['max_drawdown'])} vs {pct(m_b['max_drawdown'])}, beta {num(m_s['beta'])}.",
    f"<b>Trading:</b> in SPY in {sc['share_spy']:.1%} of months, {sc['switches']} switches "
    f"({sc['switches'] / (len(res) / 12):.2f} per year).",
]
if rf_choice == RF_TBILL:
    lines.append(f"<b>Risk-free rate:</b> T-bill average {pct(sc['avg_rf'])} p.a. Sharpe {num(m_s['sharpe'])} vs "
                 f"{num(m_b['sharpe'])}, alpha {pct(m_s['alpha'])}; CAGR, volatility, beta and drawdown are "
                 "unaffected.")
if lookback != BASE_LOOKBACK or cost_bps != BASE_COST:
    text = (f"<b>Versus the base case (10 months, 5 bp):</b> CAGR {pp(m_s['cagr'] - base['m_s']['cagr'])}, "
            f"max drawdown {pp(m_s['max_drawdown'] - base['m_s']['max_drawdown'])}, "
            f"{sc['switches'] - base['switches']:+d} switches.")
    if lookback != BASE_LOOKBACK:
        text += (" Choosing the best-looking lookback after seeing these results would be data mining, "
                 "so the prospectus keeps the 10 months fixed in advance.")
    lines.append(text)
st.markdown('<div class="takeaway">' + "".join(f"<p>{x}</p>" for x in lines) + "</div>", unsafe_allow_html=True)

# ---------------- Tabs ----------------
tab_perf, tab_measures, tab_alloc, tab_method = st.tabs(
    ["Performance", "All measures", "Allocation & signals", "Method, risks & sources"])

colors = alt.Scale(domain=[label_s, label_b], range=[STRAT_COLOR, SPY_COLOR])
shy_months = res.index[res["growth_weight"] == 0]
shade_df = pd.DataFrame({"start": shy_months - pd.offsets.MonthEnd(1), "end": shy_months})


def shading(y_min, y_max):
    df = shade_df.assign(y=y_min, y2=y_max)
    return alt.Chart(df).mark_rect(color=SHY_SHADE, opacity=0.9).encode(
        x="start:T", x2="end:T", y=alt.Y("y:Q"), y2="y2:Q")


with tab_perf:
    log_scale = st.toggle("Log scale", value=False,
                          help="On a log scale equal percentage moves have equal heights.")
    wealth = (pd.DataFrame({label_s: sc["w_s"], label_b: sc["w_b"]}).rename_axis("Date").reset_index()
              .melt("Date", var_name="Portfolio", value_name="Value"))
    y_top = float(wealth["Value"].max()) * 1.05
    y_bottom = 0.8 if log_scale else 0.0
    lines_chart = alt.Chart(wealth).mark_line(strokeWidth=2.2).encode(
        x=alt.X("Date:T", title=None),
        y=alt.Y("Value:Q", title="Value of 1.0 invested",
                scale=alt.Scale(type="log" if log_scale else "linear", domain=[y_bottom, y_top])),
        color=alt.Color("Portfolio:N", scale=colors, legend=alt.Legend(orient="top-left", title=None)),
        tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Portfolio:N", alt.Tooltip("Value:Q", format=".2f")],
    )
    st.altair_chart((shading(y_bottom, y_top) + lines_chart).properties(
        height=380, title="Cumulative performance (growth of 1.0, total returns, net of costs)"),
        width="stretch")
    st.caption("Shaded: months in which the strategy held SHY.")

    dd = (pd.DataFrame({label_s: sc["dd_s"], label_b: sc["dd_b"]}).rename_axis("Date").reset_index()
          .melt("Date", var_name="Portfolio", value_name="Drawdown"))
    dd_chart = alt.Chart(dd).mark_area(opacity=0.35, line={"strokeWidth": 1.3}).encode(
        x=alt.X("Date:T", title=None),
        y=alt.Y("Drawdown:Q", axis=alt.Axis(format="%"), title="Decline from peak", stack=None),
        color=alt.Color("Portfolio:N", scale=colors, legend=alt.Legend(orient="bottom-left", title=None)),
        tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Portfolio:N", alt.Tooltip("Drawdown:Q", format=".1%")],
    )
    st.altair_chart(dd_chart.properties(height=240, title="Drawdown from previous peak"), width="stretch")

    strat_r, spy_r = res["portfolio_return"], res["benchmark_return"]
    calendar = pd.DataFrame({
        "Trend filter": strat_r.groupby(strat_r.index.year).apply(lambda r: (1 + r).prod() - 1),
        "SPY": spy_r.groupby(spy_r.index.year).apply(lambda r: (1 + r).prod() - 1),
        "Months in SPY": res["growth_weight"].groupby(res.index.year).sum().astype(int),
        "Months in year": res["growth_weight"].groupby(res.index.year).size(),
    })
    calendar["Difference"] = calendar["Trend filter"] - calendar["SPY"]
    cal_long = (calendar[["Trend filter", "SPY"]].rename_axis("Year").reset_index()
                .melt("Year", var_name="Portfolio", value_name="Return"))
    cal_long["Year"] = cal_long["Year"].astype(str)
    year_chart = alt.Chart(cal_long).mark_bar().encode(
        x=alt.X("Year:N", title=None), xOffset="Portfolio:N",
        y=alt.Y("Return:Q", axis=alt.Axis(format="%"), title=None),
        color=alt.Color("Portfolio:N", scale=alt.Scale(domain=["Trend filter", "SPY"],
                                                       range=[STRAT_COLOR, SPY_COLOR]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Year:N", "Portfolio:N", alt.Tooltip("Return:Q", format=".2%")],
    )
    st.altair_chart(year_chart.properties(
        height=260, title=f"Calendar-year returns (first year from {res.index[0]:%B}, last year to {res.index[-1]:%B})"),
        width="stretch")
    ahead = int((calendar["Difference"] > 0.0005).sum())
    ahead_years = ", ".join(str(y) for y in calendar.index[calendar["Difference"] > 0.0005]) or "none"
    behind = int((calendar["Difference"] < -0.0005).sum())
    equal = len(calendar) - ahead - behind
    st.caption(f"Ahead of SPY in {ahead} calendar year{'s' * (ahead != 1)} ({ahead_years}), behind in {behind}, "
               f"equal (fully invested in SPY all year) in {equal}.")
    with st.expander("Calendar-year table"):
        st.dataframe(calendar.style.format({"Trend filter": "{:.2%}", "SPY": "{:.2%}", "Difference": "{:+.2%}"}),
                     width="stretch")

with tab_measures:
    rf_text = "0% p.a." if rf_choice == RF_ZERO else f"3-month T-bill (average {pct(sc['avg_rf'])} p.a.)"
    st.markdown(f"Both portfolios use the same {len(res)} monthly returns ({res.index[0]:%b %Y} – "
                f"{res.index[-1]:%b %Y}). Annualized with 12 periods per year; risk-free rate: {rf_text}; "
                "**beta is not annualized**.")
    rows = [
        ("Annualized average return", pct(m_s["annualized_average_return"]), pct(m_b["annualized_average_return"]),
         "Mean monthly return × 12 (ignores compounding)."),
        ("CAGR", pct(m_s["cagr"]), pct(m_b["cagr"]), "Compounded growth per year: what the investor experienced."),
        ("Volatility (annualized)", pct(m_s["volatility"]), pct(m_b["volatility"]),
         "Standard deviation of monthly returns × √12. Lower = calmer portfolio."),
        ("Sharpe ratio", num(m_s["sharpe"]), num(m_b["sharpe"]),
         "Mean excess return per unit of volatility (annualized)."),
        ("CAPM alpha (annualized)", pct(m_s["alpha"]), pct(m_b["alpha"]),
         "Return above what the strategy's beta to SPY predicts. Not the same as beating SPY."),
        ("Beta (monthly, not annualized)", num(m_s["beta"]), num(m_b["beta"]),
         "Sensitivity to SPY's monthly moves."),
        ("Tracking error vs SPY (annualized)", pct(m_s["tracking_error"]), "n/a",
         "Volatility of the monthly return difference to SPY."),
        ("Information ratio", num(m_s["information_ratio"]), "n/a",
         "Mean active return vs SPY / tracking error. Negative = lagged SPY on average."),
        ("Maximum drawdown", pct(m_s["max_drawdown"]), pct(m_b["max_drawdown"]), "Worst decline from a previous peak."),
        ("Growth of 1.0", num(m_s["growth_of_1"]), num(m_b["growth_of_1"]), "Final value of 1.0 invested at the start."),
    ]
    st.dataframe(pd.DataFrame(rows, columns=["Measure", label_s, label_b, "What it means"]),
                 hide_index=True, width="stretch")
    st.caption("Tracking error and information ratio are not defined for SPY against itself.")

    st.markdown("##### Sensitivity grid (notebook Section 7: lookback × trading cost)")
    grid = []
    for lb in (6, 10, 12):
        for cb in (0, 5, 20):
            g = run_scenario(lb, cb, rf_choice)
            grid.append({
                "Lookback (months)": lb, "Cost (bp)": cb, "Monthly returns": len(g["results"]),
                "Switches": g["switches"], "Share in SPY": f"{g['share_spy']:.0%}",
                "CAGR": pct(g["m_s"]["cagr"]), "Volatility": pct(g["m_s"]["volatility"]),
                "Sharpe": num(g["m_s"]["sharpe"]), "Beta": num(g["m_s"]["beta"]),
                "Max drawdown": pct(g["m_s"]["max_drawdown"]),
                "": "◀ selected" if (lb == lookback and cb == cost_bps) else "",
            })
    st.dataframe(pd.DataFrame(grid), hide_index=True, width="stretch")

with tab_alloc:
    alloc = (pd.DataFrame({"Date": res.index, "SPY": res["growth_weight"], "SHY": 1.0 - res["growth_weight"]})
             .melt("Date", var_name="Asset", value_name="Weight"))
    alloc_chart = alt.Chart(alloc).mark_area(interpolate="step-after").encode(
        x=alt.X("Date:T", title=None),
        y=alt.Y("Weight:Q", axis=alt.Axis(format="%"), title=None),
        color=alt.Color("Asset:N", scale=alt.Scale(domain=["SPY", "SHY"], range=[STRAT_COLOR, "#c9d6d4"]),
                        legend=alt.Legend(orient="top-left", title=None)),
        tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Asset:N", alt.Tooltip("Weight:Q", format=".0%")],
    )
    st.altair_chart(alloc_chart.properties(height=220, title="Portfolio holding each month"), width="stretch")

    st.markdown("##### Last 12 months")
    last = res.tail(12)
    recent = pd.DataFrame({
        "Month": last.index.strftime("%b %Y"),
        "Held": np.where(last["growth_weight"] > 0.5, "SPY", "SHY"),
        "SPY close": last["spy_close"].map(lambda v: f"{v:,.2f}"),
        f"{lookback}-month average": last["moving_average"].map(lambda v: f"{v:,.2f}"),
        "Trading cost": last["cost"].map(lambda v: "–" if v == 0 else f"{v:.2%}"),
        "Strategy return": last["portfolio_return"].map(lambda v: f"{v:+.2%}"),
        "SPY return": last["benchmark_return"].map(lambda v: f"{v:+.2%}"),
    })
    st.dataframe(recent, hide_index=True, width="stretch")
    st.caption("“Held” is the position during that month, set by the signal at the previous month-end. "
               "Close and average are the values at the end of the month shown.")
    st.download_button("Download all monthly results (CSV)",
                       data=res.to_csv(index_label="month_end").encode("utf-8"),
                       file_name=f"trend_filter_{lookback}m_{cost_bps}bp_monthly.csv", mime="text/csv")

with tab_method:
    left, right = st.columns(2)
    with left:
        st.markdown(
            f"""
            ##### Who it is for
            A U.S.-based retail investor (or an adviser) with a horizon of at least ten years who wants U.S.
            equity growth but would find a loss of half the portfolio, as in 2008, very hard to sit through.

            ##### How the backtest works
            - **Data:** {source}. Monthly bars, Jul 2002 – Oct 2026. No forward-filling; the data are checked
              for gaps, duplicates and non-positive prices.
            - **Signal:** SPY's raw month-end close vs. its average of the last {lookback} month-end closes.
            - **Timing:** the signal at the close of month *t* sets the holding for month *t+1* (no look-ahead).
              Before the first full average exists the portfolio holds SHY.
            - **Returns:** dividend-adjusted closes, i.e. total returns.
            - **Costs:** {cost_bps} bp per dollar traded; a switch trades 200% of the portfolio.
            - **Measures:** annualized average = mean × 12; volatility = st. dev. × √12; Sharpe = mean excess
              return / st. dev. × √12; beta = cov / var on monthly returns (not annualized); alpha =
              12 × [excess return − beta × SPY excess return]; information ratio = annualized active return /
              tracking error.
            - **Consistency:** `trend_filter.py` contains the notebook's functions unchanged.
            """
        )
    with right:
        st.markdown(
            f"""
            ##### Main risks and limitations
            - **One crisis drives the result:** calendar years ahead of SPY in this scenario: {ahead_years}.
            - **Whipsaw:** in a falling market with sharp rallies (2022) the rule can sell low and buy back higher.
            - **Bull-market lag:** it trails SPY when a dip is followed by a fast rebound (2019, 2023).
            - **SHY is not cash:** it lost value in 2022 when rates rose.
            - **Concentration:** U.S. large caps or U.S. Treasuries only.
            - **Not modelled:** taxes, execution at prices other than the month-end close.
            - **Data:** the Yahoo endpoint is unofficial and may revise history slightly.

            ##### Links and references
            - Source code: [{REPO_URL.replace("https://", "")}]({REPO_URL})
            - Faber (2007), *A Quantitative Approach to Tactical Asset Allocation*,
              [SSRN 962461](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461)
            - [SPY fund page](https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-500-etf-trust-spy) ·
              [SHY fund page](https://www.ishares.com/us/products/239452/ishares-1-3-year-treasury-bond-etf)

            ##### AI use
            The app was built with AI coding assistance (OpenAI Codex for the first version, Claude by
            Anthropic for the current version). The group checked that the base case reproduces the notebook
            and prospectus figures and tested every control.
            """
        )

st.divider()
st.caption(f"Moodle group AA: {MEMBERS}. Historical backtest results are not a forecast and not investment advice.")
