"""Reusable tools for the 2270 Financial Modeling assignment."""

from .data import (
    clean_price_panel,
    fetch_weekly_adjusted,
    fetch_yahoo_monthly_prices,
    inspect_price_panel,
)
from .metrics import maximum_drawdown, performance_metrics
from .portfolio import benchmark_returns, simulate_portfolio
from .signals import moving_average_backtest

__all__ = [
    "benchmark_returns",
    "clean_price_panel",
    "fetch_weekly_adjusted",
    "fetch_yahoo_monthly_prices",
    "inspect_price_panel",
    "maximum_drawdown",
    "moving_average_backtest",
    "performance_metrics",
    "simulate_portfolio",
]
