import pandas as pd

from company_resolver import _looks_like_ticker
from data_loader import normalize_quote_currency


def test_gbpence_converts_to_pounds():
    df = pd.DataFrame(
        {
            "Open": [2500.0],
            "High": [2550.0],
            "Low": [2490.0],
            "Close": [2520.0],
            "Volume": [1000],
        }
    )
    out, currency = normalize_quote_currency(df, "GBp")
    assert currency == "GBP"
    assert out["Close"].iloc[0] == 25.2
    assert out["Open"].iloc[0] == 25.0
    assert df["Close"].iloc[0] == 2520.0


def test_other_currencies_pass_through():
    df = pd.DataFrame({"Close": [100.0]})
    out, currency = normalize_quote_currency(df, "INR")
    assert currency == "INR"
    assert out["Close"].iloc[0] == 100.0


def test_ticker_shape_detection():
    assert _looks_like_ticker("AAPL")
    assert _looks_like_ticker("BRK-B")
    assert _looks_like_ticker("RELIANCE.NS")
    assert not _looks_like_ticker("Reliance Industries")
    assert not _looks_like_ticker("")
