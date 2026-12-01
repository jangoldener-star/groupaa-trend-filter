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

# Design tokens: one strong colour per portfolio, slate neutrals, white surfaces.
INK, TEXT, MUTED, BORDER, SURFACE = "#0f172a", "#334155", "#64748b", "#e2e8f0", "#f8fafc"
STRAT_COLOR, SPY_COLOR = "#0f766e", "#b45309"
SHY_SHADE, SHY_COLOR = "#e8eef4", "#cbd5e1"
GOOD, BAD = "#15803d", "#b91c1c"
FONT = "Inter, 'Source Sans Pro', system-ui, sans-serif"

st.set_page_config(page_title="Trend Filter vs SPY | Group AA · 2270 Financial Modeling",
                   page_icon=":material/trending_up:", layout="wide")
st.markdown(
    f"""
    <style>
      .block-container {{max-width: 1180px; padding-top: 2.6rem; padding-bottom: 2.5rem;}}
      h1 {{color: {INK}; font-size: 2.25rem !important; letter-spacing: -.02em; line-height: 1.15 !important;
           padding-bottom: .25rem !important;}}
      h3, h4, h5 {{color: {INK}; letter-spacing: -.01em;}}
      h4 {{font-size: 1.15rem !important; padding-top: 1rem !important;}}
      .eyebrow {{color: {STRAT_COLOR}; font-size: .76rem; font-weight: 700; letter-spacing: .12em;
                text-transform: uppercase; margin-bottom: .3rem;}}
      .lede {{color: {TEXT}; font-size: 1.02rem; line-height: 1.6; max-width: 60rem; margin-bottom: .75rem;}}
      .chips {{display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 1.4rem;}}
      .chip {{display: inline-flex; align-items: center; gap: 6px; padding: 4px 11px; border-radius: 999px;
             font-size: .8rem; font-weight: 600; border: 1px solid transparent; line-height: 1.35;}}
      .chip-base {{background: #ecfdf5; color: #065f46; border-color: #a7f3d0;}}
      .chip-scen {{background: #fffbeb; color: #92400e; border-color: #fde68a;}}
      .chip-info {{background: #fff; color: {TEXT}; border-color: {BORDER};}}
      .chip-warn {{background: #fff7ed; color: #9a3412; border-color: #fed7aa;}}
      .dot {{width: 7px; height: 7px; border-radius: 50%; display: inline-block;}}

      .kpis {{display: grid; grid-template-columns: repeat(auto-fit, minmax(178px, 1fr)); gap: 12px;
             margin-bottom: 1rem;}}
      .kpi {{background: #fff; border: 1px solid {BORDER}; border-radius: 12px; padding: 14px 16px 13px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, .05);}}
      .kpi-label {{color: {MUTED}; font-size: .74rem; font-weight: 700; letter-spacing: .06em;
                  text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
      .kpi-value {{color: {INK}; font-size: 1.9rem; font-weight: 700; letter-spacing: -.02em; line-height: 1.2;
                  margin: 4px 0 6px; font-variant-numeric: tabular-nums;}}
      .kpi-foot {{display: flex; align-items: center; justify-content: space-between; gap: 4px 6px; flex-wrap: wrap;
                 font-size: .8rem; color: {MUTED}; font-variant-numeric: tabular-nums;}}
      .delta {{font-weight: 700; padding: 2px 7px; border-radius: 6px; white-space: nowrap; font-size: .78rem;}}
      .kpi-foot span:first-child {{white-space: nowrap;}}
      .delta-good {{color: {GOOD}; background: #f0fdf4;}}
      .delta-bad {{color: {BAD}; background: #fef2f2;}}
      .delta-neutral {{color: {TEXT}; background: #f1f5f9;}}

      .summary {{display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 12px;
                margin-bottom: .75rem;}}
      .sum {{background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 12px; padding: 13px 16px;}}
      .sum-h {{font-size: .74rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
              color: {STRAT_COLOR}; margin-bottom: 4px;}}
      .sum p {{margin: 0; color: {TEXT}; font-size: .93rem; line-height: 1.55;}}
      .sum b, .note b {{color: {INK};}}
      .note {{border: 1px solid #fde68a; background: #fffbeb; border-radius: 12px; padding: 11px 16px;
             margin-bottom: .75rem; color: {TEXT}; font-size: .93rem; line-height: 1.55;}}
      .note p {{margin: 0 0 .25rem 0;}} .note p:last-child {{margin: 0;}}

      .stTabs [data-baseweb="tab-list"] {{gap: 4px; border-bottom: 1px solid {BORDER};}}
      .stTabs [data-baseweb="tab"] {{height: 44px; padding: 0 14px;}}
      .stTabs [data-baseweb="tab"] p {{font-size: .95rem; font-weight: 600;}}
      .stTabs [aria-selected="false"] p {{color: {MUTED};}}
      .legend {{display: flex; flex-wrap: wrap; gap: 16px; font-size: .82rem; color: {TEXT}; margin: -4px 0 6px;}}
      .legend span {{display: inline-flex; align-items: center; gap: 6px;}}
      .sw {{width: 14px; height: 10px; border-radius: 2px; display: inline-block;}}
      .st-key-controls {{background: {SURFACE}; margin: .35rem 0 .9rem;}}
      .st-key-controls [data-testid="stWidgetLabel"] p {{font-weight: 600; color: {INK};}}
      @media (min-width: 1000px) {{
        [data-testid="stLayoutWrapper"]:has(> .st-key-controls) {{position: sticky; top: 3rem; z-index: 990;
                                                                  background: #fff; padding-top: .6rem;}}
        .st-key-controls {{box-shadow: 0 8px 18px -12px rgba(15, 23, 42, .35);}}
      }}
      .foot {{color: {MUTED}; font-size: .82rem; line-height: 1.6;}}
      .foot a {{color: {STRAT_COLOR};}}
      @media (max-width: 640px) {{
        .block-container {{padding-top: 3.4rem;}}
        .kpis {{grid-template-columns: repeat(2, 1fr); gap: 10px;}}
        .kpi {{padding: 12px 13px;}}
        h1 {{font-size: 1.7rem !important;}}
        .kpi-value {{font-size: 1.55rem;}}
      }}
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


def styled(chart):
    """One look for every chart: Inter, slate axes, light grid, left-aligned titles."""
    return (chart.configure(font=FONT, background="#ffffff")
            .configure_view(stroke=None)
            .configure_axis(labelColor=MUTED, titleColor=MUTED, labelFontSize=12, titleFontSize=12,
                            titleFontWeight=500, gridColor="#eef2f6", domainColor="#cbd5e1", tickColor="#cbd5e1",
                            labelPadding=6)
            .configure_legend(labelColor=TEXT, labelFontSize=12.5, symbolSize=120, symbolStrokeWidth=3)
            .configure_title(anchor="start", fontSize=15, fontWeight=600, color=INK, subtitleColor=MUTED,
                             subtitleFontSize=12.5, subtitleFontWeight=400, offset=14))


def show(chart):
    st.altair_chart(styled(chart), width="stretch", theme=None)


# ---------------- Sidebar: the assumptions the user can change ----------------
def reset_base_case():
    st.session_state.lookback = BASE_LOOKBACK
    st.session_state.cost = BASE_COST
    st.session_state.rf = RF_ZERO


if "lookback" not in st.session_state:
    reset_base_case()

# ---------------- Header (title follows the lookback the user has chosen) ----------------
st.markdown('<div class="eyebrow">2270 Financial Modeling · Nova SBE · Moodle group AA</div>',
            unsafe_allow_html=True)
st.title(f"{st.session_state.lookback}-Month Trend Filter: SPY / SHY")
st.markdown(
    f'<div class="lede">At each month-end the portfolio holds <b>100% SPY</b> for the next month if SPY\'s '
    f"price is above its average of the last <b>{st.session_state.lookback}</b> month-end prices; otherwise it "
    f"holds <b>100% SHY</b> (1–3 year U.S. Treasuries). The decision uses only prices known at that month-end. "
    f"Change the assumptions below and every figure, chart and table updates.</div>",
    unsafe_allow_html=True,
)

# ---------------- Control bar: the assumptions the user can change ----------------
with st.container(border=True, key="controls"):
    c_lb, c_cost, c_rf, c_reset = st.columns([1.15, 1.15, 1.25, 0.85], gap="medium",
                                             vertical_alignment="bottom")
    lookback = c_lb.slider("Moving-average lookback (months)", 6, 12, step=1, key="lookback",
                           help="Number of month-end prices in the average. Base case: 10 months. "
                                "Shorter = faster but noisier signal. Other lookbacks are robustness checks, "
                                "not an optimization; a shorter lookback starts earlier because its first full "
                                "average exists sooner.")
    cost_bps = c_cost.slider("Transaction cost (bp per dollar traded)", 0, 20, step=1, key="cost",
                             help="A switch sells 100% and buys 100% of the portfolio, so 5 bp = 0.10% per switch. "
                                  "Base case: 5 bp.")
    rf_choice = c_rf.radio("Risk-free rate (Sharpe ratio, alpha)", [RF_ZERO, RF_TBILL], key="rf",
                           format_func=lambda x: "0% (base case)" if x == RF_ZERO else "3-month T-bill (^IRX)",
                           help="T-bill option: the ^IRX yield known at the previous month-end ÷ 12 "
                                "(as in notebook Section 7). Only Sharpe and alpha depend on it.")
    is_base = lookback == BASE_LOOKBACK and cost_bps == BASE_COST and rf_choice == RF_ZERO
    c_reset.button("Reset", on_click=reset_base_case, width="stretch",
                   type="secondary" if is_base else "primary", disabled=is_base, icon=":material/restart_alt:",
                   help="Base case = prospectus Table 1: 10 months · 5 bp · rf 0%.")

# ---------------- Calculation ----------------
try:
    _, _, _, source = get_data()
    sc = run_scenario(lookback, cost_bps, rf_choice)
    base = sc if is_base else run_scenario(BASE_LOOKBACK, BASE_COST, RF_ZERO)
except Exception as exc:  # the snapshot fallback in trend_filter.py makes this very unlikely
    st.error("The price data could not be loaded right now. Please reload the page in a minute.")
    st.caption(f"Technical detail: {type(exc).__name__}: {exc}")
    st.stop()

res, m_s, m_b = sc["results"], sc["m_s"], sc["m_b"]
label_s = f"{lookback}-month trend filter"
label_b = "SPY buy-and-hold"
live = source.startswith("Yahoo")
rf_short = "0%" if rf_choice == RF_ZERO else "T-bill"

# ---------------- Status chips ----------------
if is_base:
    status = ('<span class="chip chip-base"><span class="dot" style="background:#10b981"></span>'
              'Base case: all figures equal Table 1 of the prospectus</span>')
else:
    status = (f'<span class="chip chip-scen"><span class="dot" style="background:#f59e0b"></span>'
              f'Scenario: {lookback} months · {cost_bps} bp · rf = {rf_short} '
              f'(base case: 10 months · 5 bp · rf = 0%)</span>')
data_chip = (f'<span class="chip {"chip-info" if live else "chip-warn"}"><span class="dot" '
             f'style="background:{"#10b981" if live else "#f97316"}"></span>Data: {source}</span>')
st.markdown(
    f'<div class="chips">{status}<span class="chip chip-info">{res.index[0]:%b %Y} – {res.index[-1]:%b %Y} · '
    f'{len(res)} monthly returns</span>{data_chip}</div>',
    unsafe_allow_html=True,
)


# ---------------- Key figures: strategy value, SPY value, difference ----------------
def kpi(label, value, spy_value, diff_text, tone, tip):
    value, spy_value, diff_text = (x.replace("-", "\u2212") for x in (value, spy_value, diff_text))
    return (f'<div class="kpi" title="{tip}"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div>'
            f'<div class="kpi-foot"><span>SPY {spy_value}</span>'
            f'<span class="delta delta-{tone}">{diff_text}</span></div></div>')


def tone(diff, higher_is_better=True, tol=5e-5):
    if abs(diff) < tol:
        return "neutral"
    return "good" if (diff > 0) == higher_is_better else "bad"


# Differences of the displayed (rounded) figures, so that e.g. 9.69% vs 11.39% shows -1.70 pp.
d_cagr = round(m_s["cagr"], 4) - round(m_b["cagr"], 4)
d_vol = round(m_s["volatility"], 4) - round(m_b["volatility"], 4)
d_mdd = round(m_s["max_drawdown"], 4) - round(m_b["max_drawdown"], 4)
d_sh = round(m_s["sharpe"], 2) - round(m_b["sharpe"], 2)
cards = [
    kpi("CAGR", pct(m_s["cagr"]), pct(m_b["cagr"]), pp(d_cagr), tone(d_cagr),
        "Compounded annual growth rate, net of trading costs."),
    kpi("Volatility (ann.)", pct(m_s["volatility"]), pct(m_b["volatility"]), pp(d_vol), tone(d_vol, False),
        "Standard deviation of monthly returns × √12. Lower is calmer."),
    kpi("Max drawdown", pct(m_s["max_drawdown"]), pct(m_b["max_drawdown"]), pp(d_mdd), tone(d_mdd),
        "Worst decline from a previous peak."),
    kpi(f"Sharpe (rf = {rf_short})", num(m_s["sharpe"]), num(m_b["sharpe"]), f"{d_sh:+.2f}", tone(d_sh, tol=0.005),
        "Mean excess return per unit of volatility, annualized."),
    kpi("Beta", num(m_s["beta"]), num(m_b["beta"]), "not annualized", "neutral",
        "Sensitivity to SPY's monthly returns; SPY itself has a beta of 1.00."),
]
st.markdown('<div class="kpis">' + "".join(cards) + "</div>", unsafe_allow_html=True)

# ---------------- What the scenario means ----------------
summary = [
    ("Return", f"1.0 invested in {res.index[0] - pd.offsets.MonthEnd(1):%b %Y} grew to "
               f"<b>{m_s['growth_of_1']:.2f}</b> with the trend filter and <b>{m_b['growth_of_1']:.2f}</b> in SPY "
               f"(CAGR {pct(m_s['cagr'])} vs {pct(m_b['cagr'])})."),
    ("Risk", f"Volatility <b>{pct(m_s['volatility'])}</b> vs {pct(m_b['volatility'])}, worst drawdown "
             f"<b>{pct(m_s['max_drawdown'])}</b> vs {pct(m_b['max_drawdown'])}, beta {num(m_s['beta'])}."),
    ("Trading", f"In SPY in <b>{sc['share_spy']:.1%}</b> of months, <b>{sc['switches']}</b> switches "
                f"({sc['switches'] / (len(res) / 12):.2f} per year)."),
]
st.markdown('<div class="summary">' + "".join(
    f'<div class="sum"><div class="sum-h">{h}</div><p>{t}</p></div>' for h, t in summary) + "</div>",
    unsafe_allow_html=True)

notes = []
if rf_choice == RF_TBILL:
    notes.append(f"<b>Risk-free rate:</b> T-bill average {pct(sc['avg_rf'])} p.a. Sharpe {num(m_s['sharpe'])} vs "
                 f"{num(m_b['sharpe'])}, alpha {pct(m_s['alpha'])}; CAGR, volatility, beta and drawdown are "
                 "unaffected.")
if lookback != BASE_LOOKBACK or cost_bps != BASE_COST:
    text = (f"<b>Versus the base case (10 months, 5 bp):</b> CAGR {pp(m_s['cagr'] - base['m_s']['cagr'])}, "
            f"max drawdown {pp(m_s['max_drawdown'] - base['m_s']['max_drawdown'])}, "
            f"{sc['switches'] - base['switches']:+d} switches.")
    if lookback != BASE_LOOKBACK:
        text += (" Choosing the best-looking lookback after seeing these results would be data mining, "
                 "so the prospectus keeps the 10 months fixed in advance.")
    notes.append(text)
if notes:
    st.markdown('<div class="note">' + "".join(f"<p>{x}</p>" for x in notes) + "</div>", unsafe_allow_html=True)

st.write("")

# ---------------- Tabs ----------------
tab_perf, tab_measures, tab_alloc, tab_method = st.tabs(
    [":material/show_chart: Performance", ":material/table_chart: All measures",
     ":material/swap_horiz: Allocation & signals", ":material/menu_book: Method, risks & sources"])

colors = alt.Scale(domain=[label_s, label_b], range=[STRAT_COLOR, SPY_COLOR])
shy_months = res.index[res["growth_weight"] == 0]
shade_df = pd.DataFrame({"start": shy_months - pd.offsets.MonthEnd(1), "end": shy_months})


def shading(y_min, y_max):
    df = shade_df.assign(y=y_min, y2=y_max)
    return alt.Chart(df).mark_rect(color=SHY_SHADE).encode(
        x="start:T", x2="end:T", y=alt.Y("y:Q"), y2="y2:Q")


def legend_html(items):
    return ('<div class="legend">' + "".join(
        f'<span><i class="sw" style="background:{c}"></i>{name}</span>' for name, c in items) + "</div>")


with tab_perf:
    st.write("")
    top_l, top_r = st.columns([3, 1], vertical_alignment="center")
    with top_l:
        st.markdown(legend_html([(label_s, STRAT_COLOR), (label_b, SPY_COLOR),
                                 ("Months the strategy held SHY", SHY_COLOR)]), unsafe_allow_html=True)
    with top_r:
        log_scale = st.toggle("Log scale", value=False,
                              help="On a log scale equal percentage moves have equal heights.")
    wide = pd.DataFrame({"Date": sc["w_s"].index, "strat": sc["w_s"].values, "spy": sc["w_b"].values})
    wealth = wide.rename(columns={"strat": label_s, "spy": label_b}).melt(
        "Date", var_name="Portfolio", value_name="Value")
    y_top = float(wealth["Value"].max()) * 1.05
    y_bottom = 0.8 if log_scale else 0.0
    y_enc = alt.Y("Value:Q", title="Value of 1.0 invested",
                  scale=alt.Scale(type="log" if log_scale else "linear", domain=[y_bottom, y_top]))
    hover = alt.selection_point(nearest=True, on="pointerover", fields=["Date"], empty=False)
    lines_chart = alt.Chart(wealth).mark_line(strokeWidth=2.4).encode(
        x=alt.X("Date:T", title=None), y=y_enc,
        color=alt.Color("Portfolio:N", scale=colors, legend=None))
    dots = alt.Chart(wealth).mark_point(filled=True, size=55).encode(
        x="Date:T", y=y_enc, color=alt.Color("Portfolio:N", scale=colors, legend=None),
        opacity=alt.condition(hover, alt.value(1), alt.value(0)))
    catcher = alt.Chart(wide).mark_rule(strokeWidth=10).encode(
        x="Date:T", opacity=alt.value(0),
        tooltip=[alt.Tooltip("Date:T", format="%b %Y", title="Month-end"),
                 alt.Tooltip("strat:Q", format=".2f", title=label_s),
                 alt.Tooltip("spy:Q", format=".2f", title=label_b)]).add_params(hover)
    rule = alt.Chart(wide).mark_rule(color="#94a3b8", strokeDash=[3, 3]).encode(x="Date:T").transform_filter(hover)
    show((shading(y_bottom, y_top) + lines_chart + rule + dots + catcher).properties(
        height=400, title=alt.TitleParams("Cumulative performance",
                                          subtitle="Growth of 1.0, total returns, net of trading costs. "
                                                   "Hover for values.")))

    dd = (pd.DataFrame({label_s: sc["dd_s"], label_b: sc["dd_b"]}).rename_axis("Date").reset_index()
          .melt("Date", var_name="Portfolio", value_name="Drawdown"))
    dd_y = alt.Y("Drawdown:Q", axis=alt.Axis(format="%"), title="Decline from peak", stack=None)
    dd_area = alt.Chart(dd).transform_filter(alt.datum.Portfolio == label_b).mark_area(
        color=SPY_COLOR, opacity=0.12).encode(x=alt.X("Date:T", title=None), y=dd_y)
    dd_lines = alt.Chart(dd).mark_line(strokeWidth=1.7).encode(
        x=alt.X("Date:T", title=None), y=dd_y,
        color=alt.Color("Portfolio:N", scale=colors, legend=alt.Legend(orient="bottom-left", title=None)),
        tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Portfolio:N", alt.Tooltip("Drawdown:Q", format=".1%")])
    show((dd_area + dd_lines).properties(
        height=250, title=alt.TitleParams("Drawdown from previous peak",
                                          subtitle=f"Worst: {pct(m_s['max_drawdown'])} (trend filter) vs "
                                                   f"{pct(m_b['max_drawdown'])} (SPY)")))

    strat_r, spy_r = res["portfolio_return"], res["benchmark_return"]
    calendar = pd.DataFrame({
        "Trend filter": strat_r.groupby(strat_r.index.year).apply(lambda r: (1 + r).prod() - 1),
        "SPY": spy_r.groupby(spy_r.index.year).apply(lambda r: (1 + r).prod() - 1),
        "Months in SPY": res["growth_weight"].groupby(res.index.year).sum().astype(int),
        "Months in year": res["growth_weight"].groupby(res.index.year).size(),
    })
    calendar["Difference"] = calendar["Trend filter"] - calendar["SPY"]
    ahead = int((calendar["Difference"] > 0.0005).sum())
    ahead_years = ", ".join(str(y) for y in calendar.index[calendar["Difference"] > 0.0005]) or "none"
    behind = int((calendar["Difference"] < -0.0005).sum())
    equal = len(calendar) - ahead - behind

    st.write("")
    view = st.segmented_control("Calendar-year view", ["Difference to SPY", "Both returns"],
                                default="Difference to SPY", key="cal_view", label_visibility="collapsed")
    year_axis = alt.X("Year:N", title=None,
                      axis=alt.Axis(labelAngle=0, labelExpr="\"'\" + substring(datum.label, 2, 4)"))
    cal_title = f"Calendar-year returns (first year from {res.index[0]:%B}, last year to {res.index[-1]:%B})"
    if view != "Both returns":
        diff_df = calendar["Difference"].rename_axis("Year").reset_index()
        diff_df["Year"] = diff_df["Year"].astype(str)
        diff_df["Result"] = np.select([diff_df["Difference"] > 0.0005, diff_df["Difference"] < -0.0005],
                                      ["Ahead of SPY", "Behind SPY"], "Equal")
        bars = alt.Chart(diff_df).mark_bar(cornerRadius=2).encode(
            x=year_axis, y=alt.Y("Difference:Q", axis=alt.Axis(format="%"), title="Trend filter − SPY"),
            color=alt.Color("Result:N", scale=alt.Scale(domain=["Ahead of SPY", "Behind SPY", "Equal"],
                                                        range=[GOOD, BAD, "#94a3b8"]),
                            legend=alt.Legend(orient="top", title=None)),
            tooltip=["Year:N", alt.Tooltip("Difference:Q", format="+.2%")])
        zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#94a3b8").encode(y="y:Q")
        year_chart = bars + zero
    else:
        cal_long = (calendar[["Trend filter", "SPY"]].rename_axis("Year").reset_index()
                    .melt("Year", var_name="Portfolio", value_name="Return"))
        cal_long["Year"] = cal_long["Year"].astype(str)
        year_chart = alt.Chart(cal_long).mark_bar(cornerRadius=2).encode(
            x=year_axis, xOffset="Portfolio:N",
            y=alt.Y("Return:Q", axis=alt.Axis(format="%"), title=None),
            color=alt.Color("Portfolio:N", scale=alt.Scale(domain=["Trend filter", "SPY"],
                                                           range=[STRAT_COLOR, SPY_COLOR]),
                            legend=alt.Legend(orient="top", title=None)),
            tooltip=["Year:N", "Portfolio:N", alt.Tooltip("Return:Q", format=".2%")])
    show(year_chart.properties(height=280, title=alt.TitleParams(
        cal_title, subtitle=f"Ahead of SPY in {ahead} calendar year{'s' * (ahead != 1)} ({ahead_years}), "
                            f"behind in {behind}, equal (fully invested in SPY all year) in {equal}.")))
    with st.expander("Calendar-year table"):
        st.dataframe(calendar.style.format({"Trend filter": "{:.2%}", "SPY": "{:.2%}", "Difference": "{:+.2%}"}),
                     width="stretch")

with tab_measures:
    rf_text = "0% p.a." if rf_choice == RF_ZERO else f"3-month T-bill (average {pct(sc['avg_rf'])} p.a.)"
    st.write("")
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
    measures = pd.DataFrame(rows, columns=["Measure", label_s, label_b, "What it means"])
    st.table(measures.set_index("Measure"))
    cap_l, cap_r = st.columns([3, 1], vertical_alignment="center")
    cap_l.caption("Tracking error and information ratio are not defined for SPY against itself.")
    cap_r.download_button("Measures (CSV)", data=measures.to_csv(index=False).encode("utf-8"),
                          file_name=f"trend_filter_{lookback}m_{cost_bps}bp_measures.csv", mime="text/csv",
                          icon=":material/download:", width="stretch")

    st.markdown("#### Sensitivity grid")
    st.caption("Notebook Section 7: lookback × trading cost. The highlighted row is the scenario selected at the "
               "top (if it is one of the nine).")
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
                "Selected": "●" if (lb == lookback and cb == cost_bps) else "",
            })
    grid_df = pd.DataFrame(grid)
    st.dataframe(grid_df.style.apply(
        lambda r: ["background-color: #ecfdf5; font-weight: 600" if r["Selected"] else "" for _ in r], axis=1),
        hide_index=True, width="stretch")

with tab_alloc:
    st.write("")
    alloc = (pd.DataFrame({"Date": res.index, "SPY": res["growth_weight"], "SHY": 1.0 - res["growth_weight"]})
             .melt("Date", var_name="Asset", value_name="Weight"))
    alloc_chart = alt.Chart(alloc).mark_area(interpolate="step-after").encode(
        x=alt.X("Date:T", title=None),
        y=alt.Y("Weight:Q", axis=alt.Axis(format="%"), title=None),
        color=alt.Color("Asset:N", scale=alt.Scale(domain=["SPY", "SHY"], range=[STRAT_COLOR, SHY_COLOR]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("Date:T", format="%b %Y"), "Asset:N", alt.Tooltip("Weight:Q", format=".0%")],
    )
    show(alloc_chart.properties(height=220, title=alt.TitleParams(
        "Portfolio holding each month",
        subtitle=f"In SPY in {sc['share_spy']:.1%} of months · {sc['switches']} switches")))

    st.markdown("#### Last 12 months")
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
    st.dataframe(recent.style.apply(
        lambda r: [f"color: {STRAT_COLOR}; font-weight: 600" if (c == "Held" and r[c] == "SPY") else
                   ("color: #475569; font-weight: 600" if c == "Held" else "") for c in r.index], axis=1),
        hide_index=True, width="stretch")
    st.caption("“Held” is the position during that month, set by the signal at the previous month-end. "
               "Close and average are the values at the end of the month shown.")
    st.download_button("Download all monthly results (CSV)",
                       data=res.to_csv(index_label="month_end").encode("utf-8"),
                       file_name=f"trend_filter_{lookback}m_{cost_bps}bp_monthly.csv", mime="text/csv",
                       icon=":material/download:")

with tab_method:
    st.write("")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(
            f"""
            #### Fixed in every scenario
            Assets: SPY (S&P 500 ETF) or SHY (1–3 year U.S. Treasury ETF). Benchmark: SPY buy-and-hold over the
            same months. Prices: monthly, Jul 2002 – Oct 2026. Other lookbacks are robustness checks, not an
            optimization; a shorter lookback starts earlier because its first full average exists sooner.

            #### Who it is for
            A U.S.-based retail investor (or an adviser) with a horizon of at least ten years who wants U.S.
            equity growth but would find a loss of half the portfolio, as in 2008, very hard to sit through.

            #### How the backtest works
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
            #### Main risks and limitations
            - **One crisis drives the result:** calendar years ahead of SPY in this scenario: {ahead_years}.
            - **Whipsaw:** in a falling market with sharp rallies (2022) the rule can sell low and buy back higher.
            - **Bull-market lag:** it trails SPY when a dip is followed by a fast rebound (2019, 2023).
            - **SHY is not cash:** it lost value in 2022 when rates rose.
            - **Concentration:** U.S. large caps or U.S. Treasuries only.
            - **Not modelled:** taxes, execution at prices other than the month-end close.
            - **Data:** the Yahoo endpoint is unofficial and may revise history slightly.

            #### Links and references
            - Source code: [{REPO_URL.replace("https://", "")}]({REPO_URL})
            - Faber (2007), *A Quantitative Approach to Tactical Asset Allocation*,
              [SSRN 962461](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461)
            - [SPY fund page](https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-500-etf-trust-spy) ·
              [SHY fund page](https://www.ishares.com/us/products/239452/ishares-1-3-year-treasury-bond-etf)

            #### AI use
            The app was built with AI coding assistance (OpenAI Codex for the first version, Claude by
            Anthropic for the current version). The group checked that the base case reproduces the notebook
            and prospectus figures and tested every control.
            """
        )

st.divider()
st.markdown(f'<div class="foot"><b>Moodle group AA:</b> {MEMBERS}.<br>Historical backtest results are not a '
            f'forecast and not investment advice. Source code: <a href="{REPO_URL}">GitHub</a>.</div>',
            unsafe_allow_html=True)
