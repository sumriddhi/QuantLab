import pandas as pd

from metrics import build_trade_log, compute_performance_metrics


def _frame(close, daily, strategy, position, entries=None, exits=None) -> pd.DataFrame:
    index = pd.bdate_range("2020-01-01", periods=len(close))
    df = pd.DataFrame(
        {
            "Close": close,
            "Daily_Return": daily,
            "Strategy_Return": strategy,
            "Position": position,
        },
        index=index,
    )
    if entries is not None:
        df["Trade_Entry"] = entries
    if exits is not None:
        df["Trade_Exit"] = exits
    return df


def test_zero_trades_are_not_valid_alpha():
    df = _frame(
        close=[100, 101, 102],
        daily=[0.0, 0.01, 0.01],
        strategy=[0.0, 0.0, 0.0],
        position=[0, 0, 0],
        entries=[False, False, False],
        exits=[False, False, False],
    )
    result = compute_performance_metrics(df)
    assert result["has_trades"] is False
    assert result["valid_performance_comparison"] is False
    assert result["trade_count"] == 0
    assert result["strategy_return"] == 0.0


def test_cumulative_strategy_return():
    df = _frame(
        close=[100, 110, 121],
        daily=[0.0, 0.10, 0.10],
        strategy=[0.0, 0.10, 0.10],
        position=[1, 1, 1],
        entries=[True, False, False],
        exits=[False, False, False],
    )
    result = compute_performance_metrics(df)
    assert abs(result["strategy_return"] - 21.0) < 1e-9
    assert abs(result["market_return"] - 21.0) < 1e-9
    assert result["has_trades"] is True


def test_win_rate_counts_flat_active_days():
    df = _frame(
        close=[100, 101, 101, 102],
        daily=[0.0, 0.01, 0.0, 0.01],
        strategy=[0.0, 0.01, 0.0, 0.01],
        position=[1, 1, 1, 1],
        entries=[True, False, False, False],
        exits=[False, False, False, False],
    )
    result = compute_performance_metrics(df)
    # Execution uses prior position: days 2–4 are active (3 days, two wins).
    assert abs(result["win_rate"] - (2 / 3 * 100)) < 1e-9


def test_trade_log_pairs_entry_with_next_exit():
    df = _frame(
        close=[10, 12, 11, 15],
        daily=[0.0, 0.2, -1 / 12, 15 / 11 - 1],
        strategy=[0.0, 0.2, -1 / 12, 0.0],
        position=[1, 1, 0, 0],
        entries=[True, False, False, False],
        exits=[False, False, True, False],
    )
    log = build_trade_log(df)
    assert len(log) == 1
    assert log.iloc[0]["Entry price"] == 10
    assert log.iloc[0]["Exit price"] == 11
    assert abs(log.iloc[0]["Return %"] - 10.0) < 1e-9


def test_open_trade_marks_to_market():
    df = _frame(
        close=[10, 12, 15],
        daily=[0.0, 0.2, 0.25],
        strategy=[0.0, 0.2, 0.25],
        position=[1, 1, 1],
        entries=[True, False, False],
        exits=[False, False, False],
    )
    log = build_trade_log(df)
    assert log.iloc[0]["Exit"] == "Open"
    assert log.iloc[0]["Exit price"] == 15
    assert abs(log.iloc[0]["Return %"] - 50.0) < 1e-9
