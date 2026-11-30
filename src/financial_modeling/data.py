"""Market-data retrieval and transparent price-panel checks.

The assignment run uses Yahoo Finance's public chart endpoint through Python's
standard library. It returns both unadjusted closes (for the trend signal) and
adjusted closes (for total-return calculations). Yahoo does not provide a
stable, documented public API contract; terms, throttling, and data revisions
must be reviewed before any public deployment. Alpha Vantage's documented
weekly adapter is retained for groups with an API key.
"""

from __future__ import annotations

import os
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta, timezone

import pandas as pd

ALPHA_VANTAGE_URL = "https://www.alphavantage.co/query"
YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"


def _utc_epoch(value: date) -> int:
    return int(datetime.combine(value, time.min, tzinfo=timezone.utc).timestamp())


def fetch_yahoo_monthly_prices(
    tickers: Iterable[str],
    start_date: str,
    end_date: str,
    timeout: int = 30,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fetch monthly raw and dividend/split-adjusted closes from Yahoo.

    Dates are calendar month ends. ``end_date`` is inclusive; the chart API's
    end timestamp is exclusive. This endpoint is unofficial and can change or
    throttle requests. No API key is sent or stored.
    """
    symbols = list(dict.fromkeys(str(t).strip().upper() for t in tickers if str(t).strip()))
    if not symbols:
        raise ValueError("Provide at least one ticker.")
    start, end = pd.Timestamp(start_date).date(), pd.Timestamp(end_date).date()
    if start > end:
        raise ValueError("start_date must be on or before end_date.")
    params = urllib.parse.urlencode(
        {
            "period1": _utc_epoch(start),
            "period2": _utc_epoch(end + timedelta(days=1)),
            "interval": "1mo",
            "events": "div,splits",
        }
    )
    raw_columns: dict[str, pd.Series] = {}
    adjusted_columns: dict[str, pd.Series] = {}
    for symbol in symbols:
        url = YAHOO_CHART_URL.format(symbol=urllib.parse.quote(symbol, safe="")) + "?" + params
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; 2270-course-project/1.0)"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError):
            raise RuntimeError(
                f"Yahoo Finance request failed for {symbol}; check connectivity or retry later."
            ) from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise RuntimeError(f"Yahoo Finance returned an unreadable response for {symbol}.") from None
        chart = payload.get("chart", {})
        result = (chart.get("result") or [None])[0]
        if result is None:
            detail = (chart.get("error") or {}).get("description", "no chart data returned")
            raise RuntimeError(f"No Yahoo Finance monthly data for {symbol}: {detail}")
        timestamps = result.get("timestamp") or []
        indicators = result.get("indicators", {})
        quotes = indicators.get("quote") or [{}]
        raw_values = quotes[0].get("close") or []
        adjusted_groups = indicators.get("adjclose") or [{}]
        adjusted_values = adjusted_groups[0].get("adjclose") or []
        if not timestamps or len(timestamps) != len(raw_values) or len(timestamps) != len(adjusted_values):
            raise RuntimeError(f"Yahoo Finance price fields are incomplete for {symbol}.")
        dates = pd.to_datetime(timestamps, unit="s", utc=True).tz_convert(None).to_period("M").to_timestamp("M")
        raw = pd.Series(pd.to_numeric(raw_values, errors="coerce"), index=dates, name=symbol)
        adjusted = pd.Series(pd.to_numeric(adjusted_values, errors="coerce"), index=dates, name=symbol)
        in_range = (raw.index >= pd.Timestamp(start).to_period("M").to_timestamp("M")) & (
            raw.index <= pd.Timestamp(end).to_period("M").to_timestamp("M")
        )
        raw, adjusted = raw.loc[in_range], adjusted.loc[in_range]
        if raw.index.has_duplicates or adjusted.index.has_duplicates:
            raise RuntimeError(f"Duplicate monthly observations returned for {symbol}.")
        if raw.empty or adjusted.isna().any() or raw.isna().any():
            raise RuntimeError(f"Missing monthly raw or adjusted closes for {symbol} in the requested period.")
        raw_columns[symbol], adjusted_columns[symbol] = raw, adjusted
    raw_panel = pd.concat(raw_columns.values(), axis=1).sort_index()
    adjusted_panel = pd.concat(adjusted_columns.values(), axis=1).sort_index()
    return raw_panel, adjusted_panel


def fetch_weekly_adjusted(
    tickers: Iterable[str],
    start_date: str,
    end_date: str,
    api_key: str | None = None,
    timeout: int = 30,
) -> pd.DataFrame:
    """Fetch weekly adjusted-close prices for each ticker.

    `start_date` and `end_date` are inclusive in the returned panel. One API
    request is made per ticker. No ticker list or date range is assumed.
    """
    key = api_key or os.getenv("ALPHAVANTAGE_API_KEY")
    if not key:
        raise ValueError(
            "Set ALPHAVANTAGE_API_KEY in the environment or pass api_key explicitly."
        )
    symbols = list(dict.fromkeys(str(t).strip() for t in tickers if str(t).strip()))
    if not symbols:
        raise ValueError("Provide at least one ticker selected by the group.")
    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)
    if start > end:
        raise ValueError("start_date must be on or before end_date.")

    try:
        import requests
    except ImportError as exc:
        raise RuntimeError("Install the project dependencies from requirements.txt to retrieve API data.") from exc

    columns: dict[str, pd.Series] = {}
    for symbol in symbols:
        try:
            response = requests.get(
                ALPHA_VANTAGE_URL,
                params={
                    "function": "TIME_SERIES_WEEKLY_ADJUSTED",
                    "symbol": symbol,
                    "apikey": key,
                },
                timeout=timeout,
            )
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Market-data request failed for {symbol} ({type(exc).__name__}); check connectivity and retry."
            ) from None
        if response.status_code >= 400:
            raise RuntimeError(f"Market-data request failed for {symbol} with HTTP {response.status_code}.")
        try:
            payload = response.json()
        except ValueError:
            raise RuntimeError(f"Market-data API returned an unreadable response for {symbol}.") from None
        series = payload.get("Weekly Adjusted Time Series")
        if not series:
            detail = payload.get("Error Message") or payload.get("Note") or payload.get("Information")
            raise RuntimeError(f"No weekly adjusted data for {symbol}: {detail or payload}")
        frame = pd.DataFrame.from_dict(series, orient="index")
        if "5. adjusted close" not in frame.columns:
            raise RuntimeError(f"Adjusted-close field missing in API response for {symbol}.")
        prices = pd.to_numeric(frame["5. adjusted close"], errors="coerce")
        prices.index = pd.to_datetime(prices.index, errors="coerce")
        prices = prices.loc[prices.index.notna()].sort_index()
        prices = prices.loc[(prices.index >= start) & (prices.index <= end)]
        prices.name = symbol
        if prices.empty:
            raise RuntimeError(f"No observations for {symbol} within {start.date()}–{end.date()}.")
        columns[symbol] = prices

    return pd.concat(columns.values(), axis=1).sort_index()


def inspect_price_panel(prices: pd.DataFrame) -> dict[str, object]:
    """Return diagnostics without changing the supplied panel."""
    return {
        "rows": int(len(prices)),
        "columns": list(prices.columns),
        "duplicate_dates": int(prices.index.duplicated().sum()),
        "dates_sorted": bool(prices.index.is_monotonic_increasing),
        "missing_by_asset": prices.isna().sum().astype(int).to_dict(),
        "nonpositive_by_asset": (prices.le(0).sum()).astype(int).to_dict(),
        "first_date": str(prices.index.min().date()) if len(prices) else None,
        "last_date": str(prices.index.max().date()) if len(prices) else None,
    }


def clean_price_panel(
    prices: pd.DataFrame,
    start_date: str,
    end_date: str,
    missing_policy: str = "drop_rows",
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Validate, date-filter, and clean adjusted prices.

    The default removes dates with any missing asset observation; it never
    forward-fills prices. This avoids inventing zero returns across holidays
    or unavailable observations. The returned audit records rows removed.
    """
    if not isinstance(prices, pd.DataFrame) or prices.empty:
        raise ValueError("prices must be a non-empty pandas DataFrame.")
    if not isinstance(prices.index, pd.DatetimeIndex):
        raise TypeError("prices must have a DatetimeIndex.")
    if prices.index.has_duplicates:
        raise ValueError("Duplicate dates found in the price panel.")
    if not prices.index.is_monotonic_increasing:
        raise ValueError("Dates must be sorted in ascending order.")
    if prices.columns.has_duplicates:
        raise ValueError("Duplicate asset columns found.")
    if not prices.apply(lambda column: pd.api.types.is_numeric_dtype(column)).all():
        raise TypeError("All price columns must be numeric.")

    start, end = pd.Timestamp(start_date), pd.Timestamp(end_date)
    if start > end:
        raise ValueError("start_date must be on or before end_date.")
    filtered = prices.loc[(prices.index >= start) & (prices.index <= end)].astype(float)
    if filtered.empty:
        raise ValueError("No price observations fall within the requested sample period.")
    if filtered.le(0).any().any():
        raise ValueError("Adjusted prices must be strictly positive.")
    if missing_policy != "drop_rows":
        raise ValueError("Only the explicit missing_policy='drop_rows' is supported.")
    before = len(filtered)
    cleaned = filtered.dropna(axis=0, how="any")
    audit = {
        "rows_in_requested_period": int(before),
        "rows_removed_for_missing_values": int(before - len(cleaned)),
        "rows_after_cleaning": int(len(cleaned)),
        "missing_policy": missing_policy,
        "forward_filling_used": False,
    }
    if len(cleaned) < 2:
        raise ValueError("At least two complete price observations are required.")
    return cleaned, audit
