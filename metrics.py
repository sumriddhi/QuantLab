"""Backtest performance, risk, and trade-log helpers."""

from typing import Any, Dict

import numpy as np
import pandas as pd


def _validate_metrics_input(df: pd.DataFrame) -> None:
    required_columns = {
        "Close",
        "Daily_Return",
        "Strategy_Return",
        "Position",
    }
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(
            "Metrics input is missing required columns: "
            + ", ".join(sorted(missing))
        )
    if df.empty:
        raise ValueError("Metrics engine received an empty DataFrame.")


def compute_performance_metrics(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Compute backtest statistics.

    A strategy with zero trades is flagged so a flat book is not
    presented as outperformance.
    """

    _validate_metrics_input(df)

    clean_df = df.copy()
    strat_ret = clean_df["Strategy_Return"].fillna(0.0).astype(float)
    mkt_ret = clean_df["Daily_Return"].fillna(0.0).astype(float)

    cum_strat = (1.0 + strat_ret).cumprod()
    cum_mkt = (1.0 + mkt_ret).cumprod()

    total_strat_return = float((cum_strat.iloc[-1] - 1.0) * 100)
    total_mkt_return = float((cum_mkt.iloc[-1] - 1.0) * 100)

    running_max = cum_strat.cummax()
    drawdown_series = (
        (cum_strat - running_max) / running_max.replace(0, np.nan)
    ).fillna(0.0)
    max_drawdown = float(drawdown_series.min() * 100)

    execution_position = clean_df["Position"].shift(1).fillna(0)
    active_mask = execution_position == 1
    active_days = int(active_mask.sum())
    total_days = len(clean_df)
    market_exposure = (
        float(active_days / total_days * 100) if total_days else 0.0
    )

    active_returns = mkt_ret.loc[active_mask]
    win_rate = (
        float((active_returns > 0).mean() * 100)
        if len(active_returns)
        else 0.0
    )

    if "Trade_Entry" in clean_df.columns:
        trade_count = int(clean_df["Trade_Entry"].sum())
    else:
        trade_count = int((clean_df["Position"].diff().fillna(0) == 1).sum())

    has_trades = trade_count > 0
    if has_trades:
        no_trade_reason = None
    elif active_days == 0:
        no_trade_reason = (
            "The strategy never went long in this window."
        )
    else:
        no_trade_reason = (
            "The strategy was already long at the start of the window "
            "and never booked a new entry."
        )

    tail_20 = mkt_ret.tail(20)
    vol_20d_daily = float(tail_20.std() * 100) if len(tail_20) > 1 else 0.0
    vol_20d_annualized = vol_20d_daily * np.sqrt(252)

    if strat_ret.std() > 0:
        sharpe = float(strat_ret.mean() / strat_ret.std() * np.sqrt(252))
    else:
        sharpe = 0.0

    latest_price = float(clean_df["Close"].iloc[-1])
    daily_change = float(mkt_ret.iloc[-1] * 100)

    clean_df["Cum_Strategy"] = (cum_strat - 1.0) * 100
    clean_df["Cum_Market"] = (cum_mkt - 1.0) * 100
    clean_df["Drawdown_Pct"] = drawdown_series * 100

    return {
        "df": clean_df,
        "latest_price": latest_price,
        "daily_change": daily_change,
        "vol_20d": vol_20d_annualized,
        "vol_20d_daily": vol_20d_daily,
        "vol_20d_annualized": vol_20d_annualized,
        "sharpe": sharpe,
        "strategy_return": total_strat_return,
        "market_return": total_mkt_return,
        "excess_return": total_strat_return - total_mkt_return,
        "max_drawdown": max_drawdown,
        "win_rate": win_rate,
        "market_exposure": market_exposure,
        "active_days": active_days,
        "total_days": total_days,
        "trade_count": trade_count,
        "has_trades": has_trades,
        "no_trade_reason": no_trade_reason,
        "valid_performance_comparison": has_trades and active_days > 0,
    }


def build_trade_log(df: pd.DataFrame) -> pd.DataFrame:
    """Pair each entry with the next exit. Open trades mark-to-market at last close."""

    if df.empty or "Trade_Entry" not in df.columns:
        return pd.DataFrame(
            columns=["Entry", "Entry price", "Exit", "Exit price", "Return %"]
        )

    entries = df.index[df["Trade_Entry"].astype(bool)].tolist()
    exits = (
        df.index[df["Trade_Exit"].astype(bool)].tolist()
        if "Trade_Exit" in df.columns
        else []
    )

    last_close = float(df["Close"].iloc[-1])
    rows = []
    exit_i = 0

    for entry in entries:
        while exit_i < len(exits) and exits[exit_i] <= entry:
            exit_i += 1

        entry_px = float(df.loc[entry, "Close"])
        if exit_i < len(exits):
            exit_dt = exits[exit_i]
            exit_px = float(df.loc[exit_dt, "Close"])
            exit_i += 1
            exit_label: Any = exit_dt
        else:
            exit_dt = None
            exit_px = last_close
            exit_label = "Open"

        rows.append(
            {
                "Entry": entry,
                "Entry price": entry_px,
                "Exit": exit_label,
                "Exit price": exit_px,
                "Return %": (exit_px / entry_px - 1.0) * 100 if entry_px else 0.0,
            }
        )

    return pd.DataFrame(rows)
