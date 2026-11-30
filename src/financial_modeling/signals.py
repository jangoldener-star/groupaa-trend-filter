"""Lagged monthly trend-filter backtest."""

from __future__ import annotations

import numpy as np
import pandas as pd


def moving_average_backtest(
    close_prices: pd.DataFrame,
    adjusted_close_prices: pd.DataFrame,
    growth_asset: str = "SPY",
    defensive_asset: str = "SHY",
    lookback_months: int = 10,
    transaction_cost_bps: float = 5.0,
) -> pd.DataFrame:
    """Backtest a monthly trend filter without using a same-month signal.

    The signal uses the raw growth-asset close observed at month-end. Adjusted
    closes calculate dividend-reinvested monthly returns. A signal at t sets
    weights for the t-to-t+1 interval. The portfolio stays in the defensive
    asset until a complete moving-average signal exists. Switching between
    two fully invested assets incurs 200% gross traded notional.
    """
    if lookback_months < 2:
        raise ValueError("lookback_months must be at least 2.")
    if not np.isfinite(transaction_cost_bps) or transaction_cost_bps < 0:
        raise ValueError("transaction_cost_bps must be non-negative and finite.")
    if growth_asset == defensive_asset:
        raise ValueError("Growth and defensive assets must be different.")
    required = {growth_asset, defensive_asset}
    if not required.issubset(close_prices.columns) or not required.issubset(
        adjusted_close_prices.columns
    ):
        raise ValueError("Both selected assets must exist in raw and adjusted price panels.")
    if not close_prices.index.equals(adjusted_close_prices.index):
        raise ValueError("Raw and adjusted price panels must have identical dates.")
    if not close_prices.index.is_monotonic_increasing or close_prices.index.has_duplicates:
        raise ValueError("Monthly price dates must be unique and sorted.")
    raw = close_prices[[growth_asset, defensive_asset]].astype(float)
    adjusted = adjusted_close_prices[[growth_asset, defensive_asset]].astype(float)
    if raw.isna().any().any() or adjusted.isna().any().any():
        raise ValueError("Raw and adjusted prices must be complete before backtesting.")
    if (raw <= 0).any().any() or (adjusted <= 0).any().any():
        raise ValueError("Prices must be strictly positive.")

    moving_average = raw[growth_asset].rolling(
        window=lookback_months, min_periods=lookback_months
    ).mean()
    signal = raw[growth_asset] > moving_average
    first_signal_date = moving_average.first_valid_index()
    if first_signal_date is None:
        raise ValueError("Not enough monthly data to form the moving-average signal.")

    asset_returns = adjusted.pct_change(fill_method=None)
    evaluation_dates = asset_returns.index[asset_returns.index > first_signal_date]
    if len(evaluation_dates) < 2:
        raise ValueError("At least two monthly returns after signal warm-up are required.")

    growth_weight = signal.shift(1).reindex(evaluation_dates).fillna(False).astype(float)
    prior_target_weight = signal.shift(2).reindex(evaluation_dates).fillna(False).astype(float)
    turnover = 2.0 * (growth_weight - prior_target_weight).abs()
    growth_returns = asset_returns.loc[evaluation_dates, growth_asset]
    defensive_returns = asset_returns.loc[evaluation_dates, defensive_asset]
    gross_return = growth_weight * growth_returns + (1.0 - growth_weight) * defensive_returns
    cost_fraction = turnover * transaction_cost_bps / 10_000.0
    net_return = (1.0 + gross_return) * (1.0 - cost_fraction) - 1.0

    return pd.DataFrame(
        {
            "moving_average": moving_average.reindex(evaluation_dates),
            "signal_at_prior_month_end": signal.shift(1).reindex(evaluation_dates).astype(bool),
            "growth_weight": growth_weight,
            "growth_return": growth_returns,
            "defensive_return": defensive_returns,
            "gross_return": gross_return,
            "gross_turnover": turnover,
            "transaction_cost_fraction": cost_fraction,
            "portfolio_return": net_return,
            "benchmark_return": growth_returns,
        },
        index=evaluation_dates,
    )
