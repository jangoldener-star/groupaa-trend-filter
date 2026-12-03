"""Calculation code for the 10-month trend filter (Group AA, 2270 Financial Modeling).

The functions below are copied from the submitted notebook (2270_GroupAA_TrendFilter.ipynb,
Sections 2-4) so that the app and the notebook use identical calculations. The only addition
is `load_prices`, which falls back to a committed snapshot of the same Yahoo data if the live
API cannot be reached from the hosting server.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

# ---- Base-case parameters (identical to notebook Section 1) ----
START_DATE = "2002-07-01"
END_DATE = "2026-10-31"
GROWTH_ASSET = "SPY"
DEFENSIVE_ASSET = "SHY"
BENCHMARK = "SPY"
RATE_SERIES = "^IRX"
LOOKBACK_MONTHS = 10
TRANSACTION_COST_BPS = 5.0
RISK_FREE_RATE_ANNUAL = 0.0     # 0% option (robustness check); base case = 3-month T-bill (^IRX)
PERIODS_PER_YEAR = 12

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
SNAPSHOT_FILE = Path(__file__).parent / "data" / "yahoo_monthly_snapshot.csv"


def _utc_epoch(value: date) -> int:
    return int(datetime.combine(value, time.min, tzinfo=timezone.utc).timestamp())


def fetch_yahoo_monthly(symbol, start_date, end_date, need_adjusted=True, timeout=30):
    # Returns (raw close, adjusted close or None) as month-end indexed Series.
    start, end = pd.Timestamp(start_date).date(), pd.Timestamp(end_date).date()
    params = urllib.parse.urlencode({
        "period1": _utc_epoch(start),
        "period2": _utc_epoch(end + timedelta(days=1)),   # API end is exclusive
        "interval": "1mo",
        "events": "div,splits",
    })
    url = YAHOO_CHART_URL.format(symbol=urllib.parse.quote(symbol, safe="")) + "?" + params
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (2270-course-project)"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Yahoo Finance request failed for {symbol}; retry in a minute.") from exc
    result = (payload.get("chart", {}).get("result") or [None])[0]
    if result is None:
        raise RuntimeError(f"No Yahoo Finance data returned for {symbol}.")
    dates = (pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert(None)
             .to_period("M").to_timestamp("M"))
    raw = pd.Series(result["indicators"]["quote"][0]["close"], index=dates, name=symbol, dtype=float)
    adjusted = None
    if need_adjusted:
        adjusted = pd.Series(result["indicators"]["adjclose"][0]["adjclose"], index=dates, name=symbol, dtype=float)
    window = (dates >= pd.Timestamp(start).to_period("M").to_timestamp("M")) & \
             (dates <= pd.Timestamp(end).to_period("M").to_timestamp("M"))
    raw = raw[window]
    adjusted = adjusted[window] if adjusted is not None else None
    return raw, adjusted


def _check_panel(raw_close, adjusted_close, tbill_yield):
    # Same data checks as notebook Section 2.
    expected = pd.period_range(START_DATE, END_DATE, freq="M").to_timestamp("M")
    for panel in (raw_close, adjusted_close):
        if not panel.index.equals(expected) or panel.isna().any().any() or (panel <= 0).any().any():
            raise RuntimeError("Price panel failed the data checks.")
    if tbill_yield.reindex(expected).isna().any():
        raise RuntimeError("T-bill series failed the data checks.")


def load_prices():
    """Live Yahoo data (as in the notebook); falls back to the committed snapshot of the same data."""
    try:
        raw, adj = {}, {}
        for ticker in dict.fromkeys([GROWTH_ASSET, DEFENSIVE_ASSET, BENCHMARK]):
            raw[ticker], adj[ticker] = fetch_yahoo_monthly(ticker, START_DATE, END_DATE)
        raw_close, adjusted_close = pd.DataFrame(raw), pd.DataFrame(adj)
        tbill_yield, _ = fetch_yahoo_monthly(RATE_SERIES, START_DATE, END_DATE, need_adjusted=False)
        _check_panel(raw_close, adjusted_close, tbill_yield)
        return raw_close, adjusted_close, tbill_yield, "Yahoo Finance API (live)"
    except Exception:
        snap = pd.read_csv(SNAPSHOT_FILE, index_col="month_end", parse_dates=True)
        raw_close = snap[["SPY_close", "SHY_close"]].rename(columns=lambda c: c.split("_")[0])
        adjusted_close = snap[["SPY_adjclose", "SHY_adjclose"]].rename(columns=lambda c: c.split("_")[0])
        tbill_yield = snap["IRX_close"].rename(RATE_SERIES)
        _check_panel(raw_close, adjusted_close, tbill_yield)
        return raw_close, adjusted_close, tbill_yield, "Snapshot of the same Yahoo data (live API unavailable)"


def trend_filter_backtest(raw, adjusted, growth, defensive, lookback, cost_bps):
    # Monthly trend filter: signal at month-end t sets the holding for month t+1.
    moving_average = raw[growth].rolling(window=lookback, min_periods=lookback).mean()
    above_average = (raw[growth] > moving_average) & moving_average.notna()
    first_signal = moving_average.first_valid_index()

    # Weight held during month t = decision taken at the end of month t-1.
    growth_weight_all = above_average.shift(1, fill_value=False).astype(float)
    previous_weight_all = growth_weight_all.shift(1, fill_value=0.0)

    returns = adjusted[[growth, defensive]].pct_change(fill_method=None)
    dates = returns.index[returns.index > first_signal]          # first month after the first full signal
    w = growth_weight_all.loc[dates]
    turnover = 2.0 * (w - previous_weight_all.loc[dates]).abs()  # 200% of NAV per switch
    gross = w * returns.loc[dates, growth] + (1.0 - w) * returns.loc[dates, defensive]
    cost = turnover * cost_bps / 10_000.0
    net = (1.0 + gross) * (1.0 - cost) - 1.0
    return pd.DataFrame({
        "spy_close": raw.loc[dates, growth],
        "moving_average": moving_average.loc[dates],
        "growth_weight": w,
        "growth_return": returns.loc[dates, growth],
        "defensive_return": returns.loc[dates, defensive],
        "gross_return": gross,
        "turnover": turnover,
        "cost": cost,
        "portfolio_return": net,
        "benchmark_return": adjusted[BENCHMARK].pct_change(fill_method=None).loc[dates],
    })


def wealth_index(returns, base_date):
    return pd.concat([pd.Series([1.0], index=[pd.Timestamp(base_date)]), (1.0 + returns).cumprod()])


def max_drawdown(returns):
    wealth = wealth_index(returns, returns.index[0] - pd.offsets.MonthEnd(1))
    drawdown = wealth / wealth.cummax() - 1.0
    return float(drawdown.min()), drawdown


def performance_metrics(portfolio, benchmark, rf=0.0, periods=PERIODS_PER_YEAR):
    # rf: constant annual rate (float) or a Series of monthly rates aligned to the returns.
    if isinstance(rf, pd.Series):
        rf_periodic = rf.reindex(portfolio.index)
    else:
        rf_periodic = (1.0 + rf) ** (1.0 / periods) - 1.0
    excess, bench_excess = portfolio - rf_periodic, benchmark - rf_periodic
    beta = portfolio.cov(benchmark) / benchmark.var()
    active = portfolio - benchmark
    tracking_error = active.std() * np.sqrt(periods)
    return {
        "annualized_average_return": portfolio.mean() * periods,
        "cagr": (1.0 + portfolio).prod() ** (periods / len(portfolio)) - 1.0,
        "volatility": portfolio.std() * np.sqrt(periods),
        "sharpe": excess.mean() / portfolio.std() * np.sqrt(periods),
        "alpha": (excess.mean() - beta * bench_excess.mean()) * periods,
        "beta": beta,
        "tracking_error": tracking_error,
        "information_ratio": active.mean() * periods / tracking_error if tracking_error > 0 else np.nan,
        "max_drawdown": max_drawdown(portfolio)[0],
        "growth_of_1": (1.0 + portfolio).prod(),
    }


def tbill_monthly_rate(tbill_yield, index):
    # Yield at month-end t-1 (in % p.a.) is the known rate for month t (notebook Section 7).
    return (tbill_yield / 100.0 / PERIODS_PER_YEAR).shift(1).reindex(index)
