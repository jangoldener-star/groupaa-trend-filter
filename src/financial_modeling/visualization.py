"""Small, presentation-ready plots used by the notebook and Streamlit app."""

from __future__ import annotations

import pandas as pd
import matplotlib.pyplot as plt


def plot_cumulative_performance(
    portfolio_wealth: pd.Series,
    benchmark_wealth: pd.Series,
    portfolio_label: str = "Portfolio",
    benchmark_label: str = "Benchmark",
):
    """Plot wealth paths whose first values are both 1.0."""
    if portfolio_wealth.iloc[0] != 1.0 or benchmark_wealth.iloc[0] != 1.0:
        raise ValueError("Both cumulative-performance series must start at 1.0.")
    fig, ax = plt.subplots(figsize=(10, 5.5), constrained_layout=True)
    ax.plot(portfolio_wealth.index, portfolio_wealth.values, label=portfolio_label, linewidth=2.2, color="#1d5c63")
    ax.plot(benchmark_wealth.index, benchmark_wealth.values, label=benchmark_label, linewidth=1.8, color="#b07c36")
    ax.set_title("Cumulative performance", loc="left", fontsize=14, weight="bold")
    ax.set_ylabel("Growth of 1.0")
    ax.set_xlabel("")
    ax.grid(axis="y", color="#d9e0df", linewidth=0.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    return fig
