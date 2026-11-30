#!/usr/bin/env python3
"""Run the 10-month SPY/SHY monthly trend-filter backtest."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from financial_modeling.data import fetch_yahoo_monthly_prices  # noqa: E402
from financial_modeling.metrics import maximum_drawdown, performance_metrics  # noqa: E402
from financial_modeling.signals import moving_average_backtest  # noqa: E402
from financial_modeling.strategy_config import STRATEGY_CONFIG as CONFIG  # noqa: E402


def _read_snapshot(path: Path, start: str, end: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    frame = pd.read_csv(path, parse_dates=["Date"]).set_index("Date").sort_index()
    required = {
        "SPY_Close", "SPY_Adjusted_Close", "SHY_Close", "SHY_Adjusted_Close"
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Snapshot is missing columns: {', '.join(sorted(missing))}")
    start_month = pd.Timestamp(start).to_period("M").to_timestamp("M")
    end_month = pd.Timestamp(end).to_period("M").to_timestamp("M")
    frame = frame.loc[(frame.index >= start_month) & (frame.index <= end_month)]
    if frame.empty or frame[list(required)].isna().any().any():
        raise ValueError("Snapshot has no complete observations in the requested date range.")
    raw = frame[["SPY_Close", "SHY_Close"]].rename(
        columns={"SPY_Close": "SPY", "SHY_Close": "SHY"}
    )
    adjusted = frame[["SPY_Adjusted_Close", "SHY_Adjusted_Close"]].rename(
        columns={"SPY_Adjusted_Close": "SPY", "SHY_Adjusted_Close": "SHY"}
    )
    return raw, adjusted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("yahoo", "snapshot"), default="yahoo")
    parser.add_argument("--snapshot", type=Path, default=ROOT / "data/yahoo_monthly_snapshot.csv")
    parser.add_argument("--start", default=CONFIG["start_date"])
    parser.add_argument("--end", default=CONFIG["end_date"])
    parser.add_argument("--lookback", type=int, default=CONFIG["lookback_months"])
    parser.add_argument("--cost-bps", type=float, default=CONFIG["transaction_cost_bps"])
    parser.add_argument(
        "--output", type=Path, default=ROOT / "output/trend_filter_monthly_results.csv"
    )
    args = parser.parse_args()

    if args.source == "snapshot":
        raw, adjusted = _read_snapshot(args.snapshot, args.start, args.end)
        source_label = f"local snapshot: {args.snapshot}"
    else:
        raw, adjusted = fetch_yahoo_monthly_prices(CONFIG["tickers"], args.start, args.end)
        source_label = "Yahoo Finance public chart endpoint"

    results = moving_average_backtest(
        raw,
        adjusted,
        growth_asset=CONFIG["growth_asset"],
        defensive_asset=CONFIG["defensive_asset"],
        lookback_months=args.lookback,
        transaction_cost_bps=args.cost_bps,
    )
    metrics = performance_metrics(
        results["portfolio_return"],
        results["benchmark_return"],
        periods_per_year=int(CONFIG["periods_per_year"]),
        risk_free_rate_annual=float(CONFIG["risk_free_rate_annual"]),
    )

    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    results.rename_axis("Date").to_csv(output, date_format="%Y-%m-%d")

    print(f"Data source: {source_label}")
    print(f"Return window: {results.index[0].date()} to {results.index[-1].date()}")
    for name, value in metrics.items():
        print(f"{name}: {value:.4f}" if isinstance(value, (int, float)) else f"{name}: {value}")
    print(f"maximum_drawdown: {maximum_drawdown(results['portfolio_return']):.4f}")
    print(f"Monthly results saved to: {output}")


if __name__ == "__main__":
    main()
