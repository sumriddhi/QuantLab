import numpy as np
import pandas as pd

from strategy import run_moving_average_crossover, run_rsi_mean_reversion


def _price_frame(closes: list[float]) -> pd.DataFrame:
    index = pd.bdate_range("2020-01-01", periods=len(closes))
    close = pd.Series(closes, index=index, dtype=float)
    return pd.DataFrame({"Close": close, "Daily_Return": close.pct_change()})


def test_ma_return_uses_prior_position():
    closes = [10.0] * 20 + [20.0] * 20
    df = _price_frame(closes)
    out = run_moving_average_crossover(df, short_window=3, long_window=5)

    expected = out["Position"].shift(1).fillna(0) * out["Daily_Return"].fillna(0)
    pd.testing.assert_series_equal(
        out["Strategy_Return"],
        expected,
        check_names=False,
    )

    first_long = out.index[out["Position"] == 1][0]
    assert out.loc[first_long, "Strategy_Return"] == 0


def test_ma_rejects_inverted_windows():
    df = _price_frame([10.0, 11.0, 12.0, 13.0, 14.0])
    try:
        run_moving_average_crossover(df, short_window=10, long_window=5)
    except ValueError as exc:
        assert "smaller" in str(exc).lower()
    else:
        raise AssertionError("expected ValueError")


def test_rsi_enters_oversold_and_exits_overbought():
    down = list(np.linspace(100, 40, 40))
    up = list(np.linspace(40, 120, 40))
    df = _price_frame(down + up)
    out = run_rsi_mean_reversion(df, rsi_period=5, oversold=30, overbought=70)

    assert out["Position"].max() == 1
    assert out["Trade_Entry"].any()
    assert out["Trade_Exit"].any()

    first_entry = out.index[out["Trade_Entry"]][0]
    first_exit = out.index[out["Trade_Exit"]][0]
    assert first_entry < first_exit


def test_rsi_warmup_stays_flat():
    df = _price_frame(list(np.linspace(100, 50, 25)))
    out = run_rsi_mean_reversion(df, rsi_period=10, oversold=30, overbought=70)
    warmup = out["RSI"].isna()
    assert warmup.any()
    assert (out.loc[warmup, "Position"] == 0).all()
