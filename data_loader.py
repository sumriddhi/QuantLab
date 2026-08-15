"""Historical OHLCV download and quote-currency normalization."""

from typing import Tuple

import pandas as pd


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(df.columns, pd.MultiIndex):
        return df

    level0 = df.columns.get_level_values(0)
    if "Close" in level0:
        df.columns = level0
        return df

    df.columns = df.columns.get_level_values(-1)
    return df


def normalize_quote_currency(
    df: pd.DataFrame,
    currency: str,
) -> Tuple[pd.DataFrame, str]:
    """Convert GBp (pence) quotes to GBP so prices are not 100x too large."""

    currency = (currency or "USD").strip()
    if currency != "GBp":
        return df, currency or "USD"

    out = df.copy()
    for column in ("Open", "High", "Low", "Close"):
        if column in out.columns:
            out[column] = out[column] / 100.0
    return out, "GBP"


def load_market_data(ticker, start_date, end_date) -> pd.DataFrame:
    """
    Download split/dividend-adjusted OHLCV.

    Yahoo's daily `end` is exclusive, so the caller's end date is included
    by requesting one extra day.
    """

    import yfinance as yf

    ticker = ticker.strip().upper()
    end_exclusive = pd.Timestamp(end_date) + pd.Timedelta(days=1)

    try:
        df = yf.download(
            ticker,
            start=start_date,
            end=end_exclusive,
            progress=False,
            auto_adjust=True,
            threads=False,
        )
    except Exception as exc:
        raise ValueError(f"Could not load {ticker}: {exc}") from exc

    if df is None or df.empty:
        raise ValueError(f"No market data for {ticker} in that range.")

    df = _flatten_columns(df)

    required = ["Open", "High", "Low", "Close", "Volume"]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(
            f"Download for {ticker} is missing columns: {', '.join(missing)}."
        )

    df = df[required].copy()
    df["Close"] = pd.to_numeric(df["Close"], errors="coerce")
    df = df.dropna(subset=["Close"]).sort_index()

    if df.empty:
        raise ValueError(f"No usable close prices for {ticker} in that range.")

    df["Daily_Return"] = df["Close"].pct_change()
    df["Volatility_20"] = df["Daily_Return"].rolling(window=20).std()

    return df
