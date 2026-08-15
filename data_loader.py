import pandas as pd
import yfinance as yf


def load_market_data(ticker, start_date, end_date):
    """
    Download historical OHLCV data and calculate
    daily returns and 20-day rolling volatility.
    """

    ticker = ticker.strip().upper()

    try:
        df = yf.download(
            ticker,
            start=start_date,
            end=end_date,
            progress=False,
            auto_adjust=False
        )

        if df.empty:
            raise ValueError(
                f"No market data found for ticker '{ticker}'."
            )

        # Handle possible MultiIndex columns
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        required_columns = [
            "Open",
            "High",
            "Low",
            "Close",
            "Volume"
        ]

        df = df[required_columns].copy()

        # Calculate daily returns
        df["Daily_Return"] = df["Close"].pct_change()

        # Calculate 20-day rolling volatility
        df["Volatility_20"] = (
            df["Daily_Return"]
            .rolling(window=20)
            .std()
        )

        return df

    except Exception as e:
        raise ValueError(
            f"Error loading data for {ticker}: {str(e)}"
        )