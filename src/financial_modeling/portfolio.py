"""Simple long-only portfolio simulation with close-to-close rebalancing."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd


def _validated_weights(
    weights: Mapping[str, float], columns: pd.Index, allow_short: bool = False
) -> pd.Series:
    if set(weights) != set(columns):
        missing, extra = set(columns) - set(weights), set(weights) - set(columns)
        raise ValueError(f"Weights must match price columns; missing={missing}, extra={extra}.")
    values = pd.Series(weights, dtype=float).reindex(columns)
    if not np.isfinite(values.to_numpy()).all():
        raise ValueError("Weights must be finite numbers.")
    if not allow_short and (values < 0).any():
        raise ValueError("Negative weights require allow_short=True.")
    if not np.isclose(values.sum(), 1.0, atol=1e-8):
        raise ValueError(f"Weights must sum to 1.0; received {values.sum():.10f}.")
    return values


def _period_end_dates(index: pd.DatetimeIndex, frequency: str) -> set[pd.Timestamp]:
    period_code = {"weekly": "W", "monthly": "M", "quarterly": "Q", "annual": "Y"}.get(frequency)
    if period_code is None:
        raise ValueError("rebalance_frequency must be weekly, monthly, quarterly, annual, or None.")
    periods = index.to_period(period_code)
    return set(pd.Series(index, index=index).groupby(periods).last().tolist())


def simulate_portfolio(
    prices: pd.DataFrame,
    target_weights: Mapping[str, float],
    rebalance_frequency: str | None = "monthly",
    transaction_cost_bps: float = 0.0,
    allow_short: bool = False,
) -> pd.DataFrame:
    """Simulate holdings from adjusted close prices.

    Target weights are assumed to be known at the start date. After each
    return, holdings drift naturally. At the selected period end, the
    portfolio is reset at that close for the following observation. The final
    sample date is not rebalanced because no subsequent return interval exists.
    Costs are charged on a rebalance date as bps per dollar of gross traded
    notional (sum of absolute weight changes). No initial subscription cost is modeled.
    """
    if prices.empty or len(prices) < 2:
        raise ValueError("At least two price observations are required.")
    if not prices.index.is_monotonic_increasing or prices.index.has_duplicates:
        raise ValueError("Price dates must be unique and sorted.")
    if prices.isna().any().any() or (prices <= 0).any().any():
        raise ValueError("Prices must be complete and strictly positive before simulation.")
    if not np.isfinite(transaction_cost_bps) or transaction_cost_bps < 0:
        raise ValueError("transaction_cost_bps must be a non-negative finite number.")

    target = _validated_weights(target_weights, prices.columns, allow_short=allow_short)
    returns = prices.pct_change(fill_method=None).iloc[1:]
    rebalances = (
        _period_end_dates(prices.index, rebalance_frequency)
        if rebalance_frequency is not None
        else set()
    )
    held = target.copy()
    rows: list[dict[str, float | bool]] = []
    for date, asset_returns in returns.iterrows():
        gross_return = float((held * asset_returns).sum())
        if gross_return <= -1.0:
            raise ValueError("Portfolio return is at or below -100%; weight drift is undefined.")
        end_weights = held * (1.0 + asset_returns) / (1.0 + gross_return)
        # Do not incur a terminal rebalance cost when no post-sample interval exists.
        did_rebalance = (
            date in rebalances
            and date != prices.index[-1]
            and rebalance_frequency is not None
        )
        turnover = float((target - end_weights).abs().sum()) if did_rebalance else 0.0
        cost_fraction = transaction_cost_bps / 10_000.0 * turnover
        net_return = (1.0 + gross_return) * (1.0 - cost_fraction) - 1.0
        if did_rebalance:
            held = target.copy()
        else:
            held = end_weights
        rows.append(
            {
                "gross_return": gross_return,
                "transaction_cost_fraction": cost_fraction,
                "portfolio_return": net_return,
                "rebalanced_at_close": bool(did_rebalance),
                "gross_turnover": turnover,
            }
        )
    return pd.DataFrame(rows, index=returns.index)


def benchmark_returns(prices: pd.DataFrame, benchmark: str) -> pd.Series:
    """Calculate close-to-close adjusted-price returns for one benchmark."""
    if benchmark not in prices.columns:
        raise KeyError(f"Benchmark {benchmark!r} is not in the price panel.")
    return prices[benchmark].pct_change(fill_method=None).dropna().rename("benchmark_return")


def cumulative_performance(
    returns: pd.Series, initial_date: pd.Timestamp | str
) -> pd.Series:
    """Return wealth indexed by dates, with a 1.0 starting observation."""
    returns = returns.dropna().astype(float)
    if returns.empty:
        raise ValueError("At least one return is required.")
    base_date = pd.Timestamp(initial_date)
    if base_date >= returns.index[0]:
        raise ValueError("initial_date must precede the first return observation.")
    base = pd.Series([1.0], index=pd.DatetimeIndex([base_date]))
    growth = (1.0 + returns).cumprod()
    result = pd.concat([base, growth])
    result.name = "cumulative_performance"
    return result
