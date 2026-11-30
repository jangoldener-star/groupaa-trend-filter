"""AI-generated proposal settings; the group must review and adopt them."""

STRATEGY_CONFIG = {
    "strategy_name": "10-Month Trend Filter",
    "strategy_description": (
        "A monthly rule that holds SPY when its month-end close is above its "
        "trailing 10-month simple moving average; otherwise it holds SHY. "
        "The signal is observed at month-end and used for the next monthly interval."
    ),
    "target_clientele": (
        "US-based retail investor with access to US-listed ETFs, a long horizon "
        "of at least 10 years, and moderate-to-high tolerance for equity risk."
    ),
    "investment_objective": (
        "Participate in long-term US large-cap equity growth while using a "
        "transparent trend rule to reduce equity exposure during sustained declines."
    ),
    "investment_horizon": "At least 10 years; not suitable for near-term spending needs.",
    "risk_profile": (
        "Moderate-to-high. The rule can still experience equity drawdowns, "
        "whipsaws, and long periods of underperformance. SHY has interest-rate risk."
    ),
    "asset_rationale": (
        "SPY provides broad S&P 500 exposure. SHY holds short US Treasury bonds "
        "with 1-3 years remaining maturity and is a defensive bond allocation, not cash."
    ),
    "tickers": ["SPY", "SHY"],
    "growth_asset": "SPY",
    "defensive_asset": "SHY",
    "benchmark": "SPY",
    "lookback_months": 10,
    "start_date": "2002-07-01",
    "end_date": "2026-10-31",
    "evaluation_start_date": "2003-05-31",
    "price_frequency": "monthly",
    "periods_per_year": 12,
    "risk_free_rate_annual": 0.0,
    "transaction_cost_bps": 5.0,
    "transaction_cost_sensitivity_bps": [0.0, 5.0, 20.0],
    "lookback_sensitivity_months": [6, 10, 12],
    "allocation_rule": (
        "At each month-end, compare SPY raw close with its trailing 10-month "
        "simple moving average. Hold 100% SPY if close is strictly above the "
        "average; otherwise hold 100% SHY. Hold SHY before the first full signal. "
        "Apply each decision only to the next month's return."
    ),
    "rebalance_frequency": "signal-triggered monthly",
    "currency_and_fx_treatment": "USD returns; no FX conversion modeled.",
    "other_assumptions": (
        "Total returns use Yahoo Finance adjusted monthly closes; signals use "
        "unadjusted closes. Five bps per dollar traded; a full SPY/SHY switch "
        "trades 200% notional. Zero annual risk-free rate for base Sharpe/alpha. "
        "ETF operating expenses are already reflected in ETF returns."
    ),
    "group_name": None,
    "member_names": [],
    "approval_status": "AI-proposed; group adoption/revision required",
}
