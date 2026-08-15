"""
QuantLab - Strategy Engine
--------------------------
Technical indicators, trading signals, and bias-aware strategy returns.

Design principles:
- No look-ahead bias
- Explicit indicator warm-up handling
- Clear trade/activity tracking
- Consistent OHLCV column naming
"""

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------

def _validate_price_data(df: pd.DataFrame) -> None:
    """Validate that the input DataFrame contains the required fields."""

    required_columns = {"Close", "Daily_Return"}

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Strategy input is missing required columns: "
            f"{', '.join(sorted(missing))}"
        )

    if df.empty:
        raise ValueError("Strategy received an empty DataFrame.")


# ---------------------------------------------------------------------
# Moving Average Crossover
# ---------------------------------------------------------------------

def run_moving_average_crossover(
    df: pd.DataFrame,
    short_window: int = 20,
    long_window: int = 50
) -> pd.DataFrame:
    """
    Moving Average Crossover Strategy.

    Entry:
        Short SMA > Long SMA

    Exit:
        Short SMA <= Long SMA

    Execution:
        Position at T-1 is applied to return at T.

    This prevents look-ahead bias because today's signal cannot
    generate today's return.
    """

    _validate_price_data(df)

    if short_window >= long_window:
        raise ValueError(
            "Short window must be strictly smaller than long window."
        )

    if short_window < 2:
        raise ValueError("Short window must be at least 2.")

    if long_window < 3:
        raise ValueError("Long window must be at least 3.")

    strat_df = df.copy()

    # ---------------------------------------------------------------
    # Technical indicators
    # ---------------------------------------------------------------

    strat_df["SMA_Short"] = (
        strat_df["Close"]
        .rolling(
            window=short_window,
            min_periods=short_window
        )
        .mean()
    )

    strat_df["SMA_Long"] = (
        strat_df["Close"]
        .rolling(
            window=long_window,
            min_periods=long_window
        )
        .mean()
    )

    # ---------------------------------------------------------------
    # Trading signal
    # ---------------------------------------------------------------

    strat_df["Signal"] = 0

    valid = (
        strat_df["SMA_Short"].notna()
        & strat_df["SMA_Long"].notna()
    )

    strat_df.loc[
        valid & (strat_df["SMA_Short"] > strat_df["SMA_Long"]),
        "Signal"
    ] = 1

    # Position follows the signal.
    strat_df["Position"] = strat_df["Signal"].astype(int)

    # ---------------------------------------------------------------
    # Bias-aware returns
    # ---------------------------------------------------------------

    previous_position = (
        strat_df["Position"]
        .shift(1)
        .fillna(0)
    )

    strat_df["Strategy_Return"] = (
        previous_position * strat_df["Daily_Return"]
    ).fillna(0.0)

    # ---------------------------------------------------------------
    # Trade detection
    # ---------------------------------------------------------------

    position_change = strat_df["Position"].diff().fillna(0)

    strat_df["Buy_Signal"] = np.where(
        position_change == 1,
        strat_df["Close"],
        np.nan
    )

    strat_df["Exit_Signal"] = np.where(
        position_change == -1,
        strat_df["Close"],
        np.nan
    )

    # Count actual entries/exits
    strat_df["Trade_Entry"] = (
        position_change == 1
    )

    strat_df["Trade_Exit"] = (
        position_change == -1
    )

    return strat_df


# ---------------------------------------------------------------------
# RSI Mean Reversion
# ---------------------------------------------------------------------

def run_rsi_mean_reversion(
    df: pd.DataFrame,
    rsi_period: int = 14,
    oversold: int = 30,
    overbought: int = 70
) -> pd.DataFrame:
    """
    RSI Mean Reversion Strategy.

    Entry:
        RSI < oversold

    Exit:
        RSI > overbought

    Execution:
        Position at T-1 is applied to return at T.
    """

    _validate_price_data(df)

    if rsi_period < 2:
        raise ValueError("RSI period must be at least 2.")

    if not 0 < oversold < overbought < 100:
        raise ValueError(
            "RSI thresholds must satisfy "
            "0 < oversold < overbought < 100."
        )

    strat_df = df.copy()

    # ---------------------------------------------------------------
    # RSI calculation
    # ---------------------------------------------------------------

    delta = strat_df["Close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = (
        gain
        .ewm(
            alpha=1.0 / rsi_period,
            min_periods=rsi_period,
            adjust=False
        )
        .mean()
    )

    avg_loss = (
        loss
        .ewm(
            alpha=1.0 / rsi_period,
            min_periods=rsi_period,
            adjust=False
        )
        .mean()
    )

    # Avoid division-by-zero problems.
    rs = avg_gain / avg_loss.replace(0, np.nan)

    rsi = 100 - (100 / (1 + rs))

    # Correct edge cases:
    # - gains with zero losses -> RSI = 100
    # - losses with zero gains -> RSI = 0
    # - no movement -> RSI = 50
    rsi = rsi.mask(
        (avg_loss == 0) & (avg_gain > 0),
        100
    )

    rsi = rsi.mask(
        (avg_gain == 0) & (avg_loss > 0),
        0
    )

    rsi = rsi.mask(
        (avg_gain == 0) & (avg_loss == 0),
        50
    )

    strat_df["RSI"] = rsi

    # ---------------------------------------------------------------
    # Position state machine
    # ---------------------------------------------------------------

    position = 0
    positions = []

    for value in strat_df["RSI"]:

        # RSI unavailable during warm-up
        if pd.isna(value):
            positions.append(0)
            continue

        if value < oversold:
            position = 1

        elif value > overbought:
            position = 0

        positions.append(position)

    strat_df["Position"] = pd.Series(
        positions,
        index=strat_df.index,
        dtype=int
    )

    # ---------------------------------------------------------------
    # Bias-aware strategy return
    # ---------------------------------------------------------------

    previous_position = (
        strat_df["Position"]
        .shift(1)
        .fillna(0)
    )

    strat_df["Strategy_Return"] = (
        previous_position * strat_df["Daily_Return"]
    ).fillna(0.0)

    # ---------------------------------------------------------------
    # Trade detection
    # ---------------------------------------------------------------

    position_change = strat_df["Position"].diff().fillna(0)

    strat_df["Buy_Signal"] = np.where(
        position_change == 1,
        strat_df["Close"],
        np.nan
    )

    strat_df["Exit_Signal"] = np.where(
        position_change == -1,
        strat_df["Close"],
        np.nan
    )

    strat_df["Trade_Entry"] = (
        position_change == 1
    )

    strat_df["Trade_Exit"] = (
        position_change == -1
    )

    return strat_df