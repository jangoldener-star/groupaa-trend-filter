"""Performance measures with explicit period and risk-free-rate conventions."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _aligned(
    portfolio_returns: pd.Series, benchmark_returns: pd.Series
) -> tuple[pd.Series, pd.Series]:
    joined = pd.concat(
        [portfolio_returns.rename("portfolio"), benchmark_returns.rename("benchmark")],
        axis=1,
        join="inner",
    ).dropna()
    if len(joined) < 2:
        raise ValueError("At least two aligned portfolio and benchmark returns are required.")
    return joined["portfolio"].astype(float), joined["benchmark"].astype(float)


def performance_metrics(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    periods_per_year: int,
    risk_free_rate_annual: float = 0.0,
) -> dict[str, float]:
    """Calculate required metrics on aligned periodic returns.

    Annualized average return is the arithmetic periodic mean multiplied by
    periods_per_year. CAGR is included as a complementary compounded measure.
    Volatility, Sharpe ratio, alpha, and information ratio use the same
    periods_per_year convention. Beta is the unannualized covariance/variance
    ratio on periodic returns. The annual risk-free rate is converted to an
    effective periodic rate.
    """
    if periods_per_year <= 0:
        raise ValueError("periods_per_year must be positive.")
    if not np.isfinite(risk_free_rate_annual) or risk_free_rate_annual <= -1:
        raise ValueError("risk_free_rate_annual must be finite and greater than -100%.")
    portfolio, benchmark = _aligned(portfolio_returns, benchmark_returns)
    if (portfolio <= -1).any() or (benchmark <= -1).any():
        raise ValueError("Returns must be greater than -100%.")

    periodic_rf = (1.0 + risk_free_rate_annual) ** (1.0 / periods_per_year) - 1.0
    excess = portfolio - periodic_rf
    benchmark_excess = benchmark - periodic_rf
    benchmark_variance = benchmark.var(ddof=1)
    beta = float(portfolio.cov(benchmark) / benchmark_variance) if benchmark_variance > 0 else float("nan")
    alpha_periodic = float(excess.mean() - beta * benchmark_excess.mean())
    active = portfolio - benchmark
    total_growth = float((1.0 + portfolio).prod())
    cagr = total_growth ** (periods_per_year / len(portfolio)) - 1.0 if total_growth > 0 else float("nan")
    periodic_volatility = float(portfolio.std(ddof=1))
    active_volatility = float(active.std(ddof=1))

    return {
        "annualized_average_return": float(portfolio.mean() * periods_per_year),
        "cagr": float(cagr),
        "annualized_volatility": float(periodic_volatility * np.sqrt(periods_per_year)),
        "sharpe_ratio": float(excess.mean() / periodic_volatility * np.sqrt(periods_per_year)) if periodic_volatility > 0 else float("nan"),
        "alpha_annualized": float(alpha_periodic * periods_per_year),
        "information_ratio": float(active.mean() / active_volatility * np.sqrt(periods_per_year)) if active_volatility > 0 else float("nan"),
        "beta_unannualized": beta,
        "observations": float(len(portfolio)),
        "periodic_risk_free_rate": float(periodic_rf),
    }


def metrics_table(metrics: dict[str, float]) -> pd.DataFrame:
    """Format metrics for display without changing their definitions."""
    labels = {
        "annualized_average_return": "Annualized average return (arithmetic)",
        "cagr": "Annualized geometric return (CAGR)",
        "annualized_volatility": "Volatility (annualized)",
        "sharpe_ratio": "Sharpe ratio (annualized)",
        "alpha_annualized": "CAPM alpha (annualized)",
        "information_ratio": "Information ratio (annualized)",
        "beta_unannualized": "Beta (not annualized)",
        "observations": "Return observations",
        "periodic_risk_free_rate": "Risk-free rate (per period)",
    }
    return pd.DataFrame(
        {"Value": {labels.get(key, key): value for key, value in metrics.items()}}
    )


def maximum_drawdown(returns: pd.Series) -> float:
    """Return the worst peak-to-trough percentage decline from periodic returns."""
    clean = returns.dropna().astype(float)
    if clean.empty or (clean <= -1).any():
        raise ValueError("At least one return greater than -100% is required.")
    wealth = np.concatenate(([1.0], (1.0 + clean.to_numpy()).cumprod()))
    drawdown = wealth / np.maximum.accumulate(wealth) - 1.0
    return float(drawdown.min())
