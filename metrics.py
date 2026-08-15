"""
QuantLab - Performance & Metrics Engine
----------------------------------------
Computes backtest performance, risk statistics,
exposure, trade activity, and research notes.

Important:
A strategy with zero trades must NOT be interpreted
as having generated alpha.
"""

from typing import Dict, Any

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------

def _validate_metrics_input(df: pd.DataFrame) -> None:

    required_columns = {
        "Close",
        "Daily_Return",
        "Strategy_Return",
        "Position"
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            "Metrics input is missing required columns: "
            + ", ".join(sorted(missing))
        )

    if df.empty:
        raise ValueError(
            "Metrics engine received an empty DataFrame."
        )


# ---------------------------------------------------------------------
# Performance Metrics
# ---------------------------------------------------------------------

def compute_performance_metrics(
    df: pd.DataFrame
) -> Dict[str, Any]:
    """
    Compute quantitative backtest performance metrics.

    Zero-trade strategies are explicitly identified so that
    avoiding a falling market is not incorrectly presented
    as alpha.
    """

    _validate_metrics_input(df)

    clean_df = df.copy()

    # ---------------------------------------------------------------
    # Returns
    # ---------------------------------------------------------------

    strat_ret = (
        clean_df["Strategy_Return"]
        .fillna(0.0)
        .astype(float)
    )

    mkt_ret = (
        clean_df["Daily_Return"]
        .fillna(0.0)
        .astype(float)
    )

    # ---------------------------------------------------------------
    # Cumulative performance
    # ---------------------------------------------------------------

    cum_strat = (1.0 + strat_ret).cumprod()
    cum_mkt = (1.0 + mkt_ret).cumprod()

    total_strat_return = (
        float((cum_strat.iloc[-1] - 1.0) * 100)
        if len(cum_strat)
        else 0.0
    )

    total_mkt_return = (
        float((cum_mkt.iloc[-1] - 1.0) * 100)
        if len(cum_mkt)
        else 0.0
    )

    # ---------------------------------------------------------------
    # Drawdown
    # ---------------------------------------------------------------

    running_max = cum_strat.cummax()

    drawdown_series = (
        (cum_strat - running_max)
        / running_max.replace(0, np.nan)
    ).fillna(0.0)

    max_drawdown = (
        float(drawdown_series.min() * 100)
        if len(drawdown_series)
        else 0.0
    )

    # ---------------------------------------------------------------
    # Active exposure
    #
    # Position T-1 determines whether strategy was actually
    # exposed to the return on day T.
    # ---------------------------------------------------------------

    execution_position = (
        clean_df["Position"]
        .shift(1)
        .fillna(0)
    )

    active_mask = execution_position == 1

    active_days = int(active_mask.sum())

    total_days = len(clean_df)

    market_exposure = (
        float(active_days / total_days * 100)
        if total_days > 0
        else 0.0
    )

    # ---------------------------------------------------------------
    # Win rate
    # ---------------------------------------------------------------

    active_returns = clean_df.loc[
        active_mask,
        "Daily_Return"
    ]

    active_returns = active_returns[
        active_returns != 0
    ]

    if len(active_returns) > 0:

        winning_days = int(
            (active_returns > 0).sum()
        )

        win_rate = float(
            winning_days
            / len(active_returns)
            * 100
        )

    else:
        win_rate = 0.0

    # ---------------------------------------------------------------
    # Trade count
    # ---------------------------------------------------------------

    if "Trade_Entry" in clean_df.columns:

        trade_count = int(
            clean_df["Trade_Entry"].sum()
        )

    else:

        position_change = (
            clean_df["Position"]
            .diff()
            .fillna(0)
        )

        trade_count = int(
            (position_change == 1).sum()
        )

    # ---------------------------------------------------------------
    # No-trade detection
    # ---------------------------------------------------------------

    has_trades = trade_count > 0

    no_trade_reason = None

    if not has_trades:

        if active_days == 0:

            no_trade_reason = (
                "The strategy generated no active positions "
                "during the selected period."
            )

        else:

            no_trade_reason = (
                "The strategy did not generate a completed "
                "entry signal during the selected period."
            )

    # ---------------------------------------------------------------
    # Volatility
    # ---------------------------------------------------------------

    tail_20 = mkt_ret.tail(20)

    vol_20d_daily = (
        float(tail_20.std() * 100)
        if len(tail_20) > 1
        else 0.0
    )

    vol_20d_annualized = (
        vol_20d_daily * np.sqrt(252)
    )

    # ---------------------------------------------------------------
    # Latest price
    # ---------------------------------------------------------------

    # IMPORTANT:
    # data_loader.py uses "Close", NOT "Close_Price".

    latest_price = (
        float(clean_df["Close"].iloc[-1])
        if len(clean_df)
        else 0.0
    )

    daily_change = (
        float(clean_df["Daily_Return"].iloc[-1] * 100)
        if len(clean_df)
        else 0.0
    )

    # ---------------------------------------------------------------
    # Excess return
    # ---------------------------------------------------------------

    excess_return = (
        total_strat_return
        - total_mkt_return
    )

    # ---------------------------------------------------------------
    # Attach chart series
    # ---------------------------------------------------------------

    clean_df["Cum_Strategy"] = (
        cum_strat - 1.0
    ) * 100

    clean_df["Cum_Market"] = (
        cum_mkt - 1.0
    ) * 100

    clean_df["Drawdown_Pct"] = (
        drawdown_series * 100
    )

    # ---------------------------------------------------------------
    # Research validity
    # ---------------------------------------------------------------

    valid_performance_comparison = (
        has_trades
        and active_days > 0
    )

    # ---------------------------------------------------------------
    # Return
    # ---------------------------------------------------------------

    return {

        "df": clean_df,

        "latest_price": latest_price,

        "daily_change": daily_change,

        "vol_20d": vol_20d_daily,

        "vol_20d_annualized": vol_20d_annualized,

        "strategy_return": total_strat_return,

        "market_return": total_mkt_return,

        "excess_return": excess_return,

        "max_drawdown": max_drawdown,

        "win_rate": win_rate,

        "market_exposure": market_exposure,

        "active_days": active_days,

        "total_days": total_days,

        "trade_count": trade_count,

        "has_trades": has_trades,

        "no_trade_reason": no_trade_reason,

        "valid_performance_comparison":
            valid_performance_comparison
    }


# ---------------------------------------------------------------------
# Research Notes
# ---------------------------------------------------------------------

def generate_research_notes(
    metrics: Dict[str, Any],
    strategy_name: str
) -> Dict[str, str]:
    """
    Generate factual research notes.

    Never describe a zero-trade strategy as outperforming.
    """

    strat_ret = metrics["strategy_return"]
    mkt_ret = metrics["market_return"]
    diff = metrics["excess_return"]
    dd = metrics["max_drawdown"]
    wr = metrics["win_rate"]
    exp = metrics["market_exposure"]

    # ---------------------------------------------------------------
    # Zero-trade case
    # ---------------------------------------------------------------

    if not metrics["has_trades"]:

        performance = (
            f"{strategy_name} generated no trades during "
            f"the selected period. The {strat_ret:+.2f}% "
            f"strategy return should not be interpreted as "
            f"alpha or meaningful outperformance."
        )

        risk = (
            f"The strategy had {exp:.1f}% market exposure "
            f"and therefore did not meaningfully participate "
            f"in the selected market period."
        )

        signal_quality = (
            "No valid trading activity was generated, so "
            "win rate and strategy performance cannot be "
            "meaningfully evaluated."
        )

        return {
            "performance": performance,
            "risk": risk,
            "signal_quality": signal_quality
        }

    # ---------------------------------------------------------------
    # Normal case
    # ---------------------------------------------------------------

    if diff >= 0:

        performance = (
            f"{strategy_name} returned "
            f"{strat_ret:+.2f}%, outperforming "
            f"buy-and-hold by {abs(diff):.2f}%."
        )

    else:

        performance = (
            f"{strategy_name} returned "
            f"{strat_ret:+.2f}%, underperforming "
            f"buy-and-hold by {abs(diff):.2f}%."
        )

    risk = (
        f"Maximum strategy drawdown reached "
        f"{dd:.2f}% with {exp:.1f}% market exposure."
    )

    signal_quality = (
        f"The strategy generated a {wr:.2f}% "
        f"positive-return rate across active trading days."
    )

    return {
        "performance": performance,
        "risk": risk,
        "signal_quality": signal_quality
    }