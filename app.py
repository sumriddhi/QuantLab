"""
QuantLab - Financial Research Terminal
=======================================

Quantitative strategy backtesting and market research terminal.

Expected modules:
    company_resolver.py
    data_loader.py
    strategy.py
    metrics.py
"""

import datetime
from typing import Optional, Tuple, Dict, Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import company_resolver
import data_loader
import strategy
import metrics


# =============================================================================
# PAGE CONFIG
# =============================================================================

st.set_page_config(
    page_title="QuantLab | Strategy Terminal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =============================================================================
# CSS
# =============================================================================

DARK_TERMINAL_STYLE = """
<style>

:root {
    --bg-app: #080b11;
    --bg-sidebar: #0d121d;
    --bg-card: #111726;
    --border-subtle: #1e293b;
    --text-main: #f1f5f9;
    --text-muted: #94a3b8;
    --text-dim: #64748b;
    --cyan-glow: #00d2ff;
    --green-pos: #10b981;
    --red-neg: #f43f5e;
}

.stApp {
    background: #080b11;
    color: #f1f5f9;
}

.block-container {
    max-width: 1550px;
    padding-top: 1.5rem !important;
    padding-bottom: 2.5rem !important;
}

[data-testid="stSidebar"] {
    background: #0d121d !important;
}

[data-testid="stSidebar"] > div:first-child {
    background: #0d121d !important;
}

.sidebar-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 22px;
}

.sidebar-logo {
    width: 28px;
    height: 28px;
    border-radius: 5px;
    background: linear-gradient(135deg, #00d2ff, #3a7bd5);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    color: #080b11;
}

.sidebar-title {
    font-family: monospace;
    font-size: 1.05rem;
    font-weight: 700;
    letter-spacing: 2px;
}

.asset-pill {
    background: #111726;
    border: 1px solid #1e293b;
    border-radius: 6px;
    padding: 10px 12px;
    margin-top: 5px;
    margin-bottom: 20px;
}

.asset-name {
    font-size: 0.9rem;
    font-weight: 600;
    color: #f1f5f9;
}

.asset-ticker {
    font-family: monospace;
    font-size: 0.75rem;
    color: #00d2ff;
    margin-top: 3px;
}

.terminal-topbar {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    border-bottom: 1px solid #1e293b;
    padding-bottom: 16px;
    margin-bottom: 20px;
}

.terminal-title-h1 {
    font-size: 1.5rem;
    font-weight: 700;
    margin-top: 4px;
}

.terminal-symbol-meta {
    font-family: monospace;
    font-size: 0.8rem;
    color: #00d2ff;
}

.date-range-badge {
    font-family: monospace;
    font-size: 0.8rem;
    background: #111726;
    border: 1px solid #1e293b;
    padding: 7px 12px;
    border-radius: 6px;
    color: #94a3b8;
}

.metric-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-bottom: 20px;
}

.terminal-card {
    background: #111726;
    border: 1px solid #1e293b;
    border-radius: 6px;
    padding: 15px;
}

.card-label {
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    color: #64748b;
    letter-spacing: 0.03em;
}

.card-value {
    font-family: monospace;
    font-size: 1.35rem;
    font-weight: 600;
    color: #f1f5f9;
    margin-top: 5px;
}

.pos-text {
    color: #10b981 !important;
}

.neg-text {
    color: #f43f5e !important;
}

.chart-container-card {
    background: #111726;
    border: 1px solid #1e293b;
    border-radius: 6px;
    padding: 16px;
    margin-bottom: 20px;
}

.chart-title {
    font-size: 0.82rem;
    font-weight: 600;
    text-transform: uppercase;
    color: #94a3b8;
    margin-bottom: 10px;
}

.insight-card {
    background: #0d1320;
    border-left: 3px solid #00d2ff;
    padding: 13px 16px;
    border-radius: 0 6px 6px 0;
    margin-bottom: 10px;
}

.insight-title {
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    color: #94a3b8;
    margin-bottom: 4px;
}

.insight-body {
    font-size: 0.86rem;
    line-height: 1.45;
    color: #f1f5f9;
}

@media (max-width: 900px) {
    .metric-grid {
        grid-template-columns: repeat(2, 1fr);
    }

    .terminal-topbar {
        flex-direction: column;
        align-items: flex-start;
        gap: 12px;
    }
}

</style>
"""

st.markdown(DARK_TERMINAL_STYLE, unsafe_allow_html=True)


# =============================================================================
# COMPATIBILITY WRAPPERS
# =============================================================================

# =============================================================================
# COMPANY / TICKER RESOLUTION
# =============================================================================

def resolve_asset(query: str) -> Dict[str, Any]:
    """
    Resolve a company name or ticker through company_resolver.py.

    This function guarantees that the caller ALWAYS receives
    a valid dictionary with a normalized status.

    Valid statuses:
        valid
        private
        invalid
    """

    # -------------------------------------------------------------------------
    # EMPTY INPUT
    # -------------------------------------------------------------------------

    if query is None:
        query = ""

    clean_query = str(query).strip()

    if not clean_query:
        return {
            "status": "invalid",
            "ticker": None,
            "company_name": "",
            "exchange": None,
            "quote_type": None,
            "display_symbol": None,
            "message": "Please enter a company name or ticker symbol.",
        }

    # -------------------------------------------------------------------------
    # CALL RESOLVER
    # -------------------------------------------------------------------------

    try:
        resolver_function = getattr(
            company_resolver,
            "resolve_company_or_ticker",
            None,
        )

        if resolver_function is None:
            return {
                "status": "invalid",
                "ticker": None,
                "company_name": clean_query,
                "exchange": None,
                "quote_type": None,
                "display_symbol": None,
                "message": (
                    "company_resolver.py does not contain "
                    "resolve_company_or_ticker()."
                ),
            }

        result = resolver_function(clean_query)

    except Exception as exc:
        return {
            "status": "invalid",
            "ticker": None,
            "company_name": clean_query,
            "exchange": None,
            "quote_type": None,
            "display_symbol": None,
            "message": f"Company resolution failed: {exc}",
        }

    # -------------------------------------------------------------------------
    # RESOLVER RETURNED NONE
    # -------------------------------------------------------------------------

    if result is None:
        return {
            "status": "invalid",
            "ticker": None,
            "company_name": clean_query,
            "exchange": None,
            "quote_type": None,
            "display_symbol": None,
            "message": (
                "Company resolver returned no result. "
                "Please check company_resolver.py."
            ),
        }

    # -------------------------------------------------------------------------
    # RESOLVER RETURNED WRONG TYPE
    # -------------------------------------------------------------------------

    if not isinstance(result, dict):
        return {
            "status": "invalid",
            "ticker": None,
            "company_name": clean_query,
            "exchange": None,
            "quote_type": None,
            "display_symbol": None,
            "message": (
                "Company resolver returned an invalid response type."
            ),
        }

    # -------------------------------------------------------------------------
    # EXTRACT STATUS
    # -------------------------------------------------------------------------

    raw_status = result.get("status")

    # -------------------------------------------------------------------------
    # MISSING STATUS
    # -------------------------------------------------------------------------

    if raw_status is None:
        ticker = result.get("ticker")

        if ticker:
            raw_status = "valid"
        else:
            return {
                "status": "invalid",
                "ticker": None,
                "company_name": result.get(
                    "company_name",
                    clean_query,
                ),
                "exchange": result.get("exchange"),
                "quote_type": result.get("quote_type"),
                "display_symbol": result.get("display_symbol"),
                "message": result.get(
                    "message",
                    "Resolver did not return a valid status.",
                ),
            }

    # -------------------------------------------------------------------------
    # NORMALIZE STATUS
    # -------------------------------------------------------------------------

    status = str(raw_status).strip().lower()

    # Some implementations may accidentally return values such as:
    # "VALID", "Valid", etc.
    #
    # Normalize them here.

    if status not in {
        "valid",
        "private",
        "invalid",
    }:
        return {
            "status": "invalid",
            "ticker": None,
            "company_name": result.get(
                "company_name",
                clean_query,
            ),
            "exchange": result.get("exchange"),
            "quote_type": result.get("quote_type"),
            "display_symbol": result.get("display_symbol"),
            "message": (
                f"Invalid resolver status returned: {raw_status}"
            ),
        }

    # -------------------------------------------------------------------------
    # EXTRACT VALUES
    # -------------------------------------------------------------------------

    ticker = result.get("ticker")

    company_name = result.get(
        "company_name"
    ) or clean_query

    exchange = result.get(
        "exchange"
    )

    quote_type = result.get(
        "quote_type"
    )

    display_symbol = result.get(
        "display_symbol"
    )

    # -------------------------------------------------------------------------
    # VALID RESULT
    # -------------------------------------------------------------------------

    if status == "valid":

        # A valid company MUST have a ticker.
        if not ticker:
            return {
                "status": "invalid",
                "ticker": None,
                "company_name": company_name,
                "exchange": exchange,
                "quote_type": quote_type,
                "display_symbol": display_symbol,
                "message": (
                    "Resolver marked the company as valid "
                    "but did not return a ticker."
                ),
            }

        # Build display symbol if resolver did not provide one.
        if not display_symbol:
            if exchange:
                display_symbol = (
                    f"{ticker} • {exchange}"
                )
            else:
                display_symbol = ticker

        return {
            "status": "valid",
            "ticker": str(ticker).strip().upper(),
            "company_name": company_name,
            "exchange": exchange or "MARKET",
            "quote_type": quote_type or "EQUITY",
            "display_symbol": display_symbol,
            "message": result.get(
                "message",
                "Company resolved successfully.",
            ),
        }

    # -------------------------------------------------------------------------
    # PRIVATE RESULT
    # -------------------------------------------------------------------------

    if status == "private":

        return {
            "status": "private",
            "ticker": None,
            "company_name": company_name,
            "exchange": None,
            "quote_type": None,
            "display_symbol": None,
            "message": result.get(
                "message",
                f"{company_name} is privately held.",
            ),
        }

    # -------------------------------------------------------------------------
    # INVALID RESULT
    # -------------------------------------------------------------------------

    return {
        "status": "invalid",
        "ticker": None,
        "company_name": company_name,
        "exchange": exchange,
        "quote_type": quote_type,
        "display_symbol": display_symbol,
        "message": result.get(
            "message",
            f"No publicly traded security found for '{clean_query}'.",
        ),
    }





def fetch_market_data(
    ticker: str,
    start: datetime.date,
    end: datetime.date,
) -> Tuple[Optional[pd.DataFrame], Optional[str]]:

    load_fn = (
        getattr(data_loader, "load_stock_data", None)
        or getattr(data_loader, "load_market_data", None)
    )

    if load_fn is None:
        return None, (
            "No valid data loader function found in data_loader.py."
        )

    try:

        result = load_fn(ticker, start, end)

        if isinstance(result, tuple) and len(result) == 2:

            df, error = result

            if error:
                return None, str(error)

            if df is None:
                return None, "Data loader returned no market data."

            return df, None

        if isinstance(result, pd.DataFrame):

            if result.empty:
                return None, (
                    f"No historical records found for {ticker}."
                )

            return result, None

        return None, (
            "Unexpected data format returned from data_loader.py."
        )

    except Exception as exc:
        return None, str(exc)


def execute_strategy(
    df: pd.DataFrame,
    strat_type: str,
    **kwargs,
) -> pd.DataFrame:

    if df is None or df.empty:
        raise ValueError("No market data is available.")

    available_bars = len(df)

    if strat_type == "Moving Average Crossover":

        short_window = int(kwargs.get("short_window", 20))
        long_window = int(kwargs.get("long_window", 50))

        if short_window >= long_window:
            raise ValueError(
                "Short moving average window must be smaller "
                "than the long moving average window."
            )

        minimum_required = long_window + 20

        if available_bars < minimum_required:
            raise ValueError(
                f"Insufficient historical data. "
                f"{available_bars} sessions available; "
                f"at least {minimum_required} recommended."
            )

        fn = getattr(
            strategy,
            "run_moving_average_crossover",
            None,
        )

        if fn is None:
            raise ValueError(
                "run_moving_average_crossover() was not found "
                "in strategy.py."
            )

        return fn(
            df.copy(),
            short_window=short_window,
            long_window=long_window,
        )

    if strat_type == "RSI Mean Reversion":

        rsi_period = int(kwargs.get("rsi_period", 14))
        oversold = int(kwargs.get("oversold", 30))
        overbought = int(kwargs.get("overbought", 70))

        if oversold >= overbought:
            raise ValueError(
                "Oversold threshold must be lower than "
                "overbought threshold."
            )

        minimum_required = rsi_period + 20

        if available_bars < minimum_required:
            raise ValueError(
                f"Insufficient historical data. "
                f"{available_bars} sessions available; "
                f"at least {minimum_required} recommended."
            )

        fn = getattr(
            strategy,
            "run_rsi_mean_reversion",
            None,
        )

        if fn is None:
            raise ValueError(
                "run_rsi_mean_reversion() was not found "
                "in strategy.py."
            )

        return fn(
            df.copy(),
            rsi_period=rsi_period,
            oversold=oversold,
            overbought=overbought,
        )

    raise ValueError(f"Unknown strategy: {strat_type}")


# =============================================================================
# METRICS
# =============================================================================

def calculate_metrics(df: pd.DataFrame) -> Dict[str, Any]:

    if df is None or df.empty:
        raise ValueError("Cannot calculate metrics from empty data.")

    clean_df = df.copy()

    if "Close" not in clean_df.columns:
        raise ValueError("Close column is missing from dataset.")

    clean_df["Close"] = pd.to_numeric(
        clean_df["Close"],
        errors="coerce",
    )

    clean_df = clean_df.dropna(subset=["Close"])

    if "Daily_Return" not in clean_df.columns:
        clean_df["Daily_Return"] = (
            clean_df["Close"]
            .pct_change()
            .fillna(0.0)
        )

    if "Position" not in clean_df.columns:
        clean_df["Position"] = 0

    if "Strategy_Return" not in clean_df.columns:

        execution_position = (
            clean_df["Position"]
            .shift(1)
            .fillna(0)
        )

        clean_df["Strategy_Return"] = (
            execution_position
            * clean_df["Daily_Return"]
        )

    strat_ret = clean_df["Strategy_Return"].fillna(0.0)
    mkt_ret = clean_df["Daily_Return"].fillna(0.0)

    cum_strat = (1 + strat_ret).cumprod()
    cum_mkt = (1 + mkt_ret).cumprod()

    strategy_return = (
        float((cum_strat.iloc[-1] - 1) * 100)
        if len(cum_strat)
        else 0.0
    )

    market_return = (
        float((cum_mkt.iloc[-1] - 1) * 100)
        if len(cum_mkt)
        else 0.0
    )

    excess_return = strategy_return - market_return

    running_max = cum_strat.cummax()

    drawdown = (
        (cum_strat - running_max)
        / running_max.replace(0, np.nan)
    ).fillna(0)

    max_drawdown = (
        float(drawdown.min() * 100)
        if len(drawdown)
        else 0.0
    )

    execution_position = (
        clean_df["Position"]
        .shift(1)
        .fillna(0)
    )

    active_mask = execution_position == 1

    active_days = int(active_mask.sum())
    total_days = len(clean_df)

    market_exposure = (
        active_days / total_days * 100
        if total_days
        else 0.0
    )

    active_returns = clean_df.loc[
        active_mask,
        "Strategy_Return",
    ]

    active_returns = active_returns[
        active_returns != 0
    ]

    win_rate = (
        float((active_returns > 0).mean() * 100)
        if len(active_returns)
        else 0.0
    )

    position_change = (
        clean_df["Position"]
        .diff()
        .fillna(0)
    )

    trade_count = int(
        (position_change > 0).sum()
    )

    has_trades = trade_count > 0

    tail_20 = mkt_ret.tail(20)

    vol_20d = (
        float(tail_20.std() * 100)
        if len(tail_20) > 1
        else 0.0
    )

    vol_20d_annualized = (
        vol_20d * np.sqrt(252)
    )

    latest_price = float(
        clean_df["Close"].iloc[-1]
    )

    daily_change = (
        float(mkt_ret.iloc[-1] * 100)
        if len(mkt_ret)
        else 0.0
    )

    clean_df["Cum_Strategy"] = (
        cum_strat - 1
    ) * 100

    clean_df["Cum_Market"] = (
        cum_mkt - 1
    ) * 100

    clean_df["Drawdown_Pct"] = (
        drawdown * 100
    )

    # Determine no-trade reason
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

    return {
        "df": clean_df,
        "latest_price": latest_price,
        "daily_change": daily_change,
        "vol_20d": vol_20d,
        "vol_20d_annualized": vol_20d_annualized,
        "strategy_return": strategy_return,
        "market_return": market_return,
        "excess_return": excess_return,
        "max_drawdown": max_drawdown,
        "win_rate": win_rate,
        "active_days": active_days,
        "total_days": total_days,
        "market_exposure": market_exposure,
        "trade_count": trade_count,
        "has_trades": has_trades,
        "no_trade_reason": no_trade_reason,
        "valid_performance_comparison": (
            has_trades and active_days > 0
        ),
    }


# =============================================================================
# SIDEBAR
# =============================================================================

with st.sidebar:

    st.html(
        """
        <div class="sidebar-header">
            <div class="sidebar-logo">Q</div>
            <div class="sidebar-title">QUANTLAB</div>
        </div>
        """
    )

    user_search = st.text_input(
        "Search Instrument",
        value="Apple",
        placeholder="e.g. Apple, Tesla, Reliance, SPY...",
        help=(
            "Search for publicly traded companies, ETFs, "
            "or enter a ticker symbol."
        ),
    )

    resolved = resolve_asset(user_search)

    resolution_status = str(
    resolved.get("status", "invalid")
).strip().lower()

    if resolution_status == "private":

        st.warning(
            f"🏢 {resolved.get('message')}"
        )

        st.info(
            "QuantLab currently supports publicly traded "
            "equities and ETFs."
        )

        st.stop()

    if resolution_status == "invalid":

        st.error(
            f"Company Resolution Error: "
            f"{resolved.get('message')}"
        )

        st.stop()

    if resolution_status != "valid":

        st.error(
            f"Unexpected company resolution response: "
            f"{resolution_status}"
        )

        st.stop()

    ticker_symbol = resolved.get("ticker")

    company_name = resolved.get(
        "company_name",
        ticker_symbol,
    )

    display_symbol = resolved.get(
        "display_symbol",
        ticker_symbol,
    )

    if not ticker_symbol:

        st.error(
            "Resolver returned no ticker symbol."
        )

        st.stop()

    st.html(
        f"""
        <div class="asset-pill">
            <div class="asset-name">
                {company_name}
            </div>

            <div class="asset-ticker">
                {display_symbol}
            </div>
        </div>
        """
    )

    # -------------------------------------------------------------------------
    # DATES
    # -------------------------------------------------------------------------

    default_end = datetime.date.today()

    default_start = (
        default_end
        - datetime.timedelta(days=365 * 3)
    )

    c_d1, c_d2 = st.columns(2)

    with c_d1:
        start_date = st.date_input(
            "Start Date",
            value=default_start,
        )

    with c_d2:
        end_date = st.date_input(
            "End Date",
            value=default_end,
        )

    if start_date >= end_date:

        st.error(
            "Start date must precede end date."
        )

        st.stop()

    # -------------------------------------------------------------------------
    # STRATEGY
    # -------------------------------------------------------------------------

    st.html(
        """
        <div style="
            font-size:0.75rem;
            text-transform:uppercase;
            letter-spacing:0.06em;
            color:#94a3b8;
            margin-bottom:0.5rem;
            font-weight:600;
        ">
            Model Selection
        </div>
        """
    )

    strategy_type = st.selectbox(
        "Strategy",
        [
            "Moving Average Crossover",
            "RSI Mean Reversion",
        ],
    )

    strategy_kwargs = {}

    if strategy_type == "Moving Average Crossover":

        c_w1, c_w2 = st.columns(2)

        with c_w1:
            short_w = st.number_input(
                "Short Window",
                min_value=3,
                max_value=150,
                value=20,
                step=1,
            )

        with c_w2:
            long_w = st.number_input(
                "Long Window",
                min_value=5,
                max_value=300,
                value=50,
                step=1,
            )

        if short_w >= long_w:

            st.error(
                "Short window must be smaller than "
                "Long window."
            )

            st.stop()

        strategy_kwargs = {
            "short_window": int(short_w),
            "long_window": int(long_w),
        }

    else:

        rsi_p = st.number_input(
            "RSI Period",
            min_value=2,
            max_value=50,
            value=14,
            step=1,
        )

        c_r1, c_r2 = st.columns(2)

        with c_r1:
            oversold_th = st.number_input(
                "Oversold",
                min_value=5,
                max_value=45,
                value=30,
                step=5,
            )

        with c_r2:
            overbought_th = st.number_input(
                "Overbought",
                min_value=55,
                max_value=95,
                value=70,
                step=5,
            )

        if oversold_th >= overbought_th:

            st.error(
                "Oversold must be lower than "
                "Overbought."
            )

            st.stop()

        strategy_kwargs = {
            "rsi_period": int(rsi_p),
            "oversold": int(oversold_th),
            "overbought": int(overbought_th),
        }


# =============================================================================
# DATA INGESTION
# =============================================================================

data_df, fetch_err = fetch_market_data(
    ticker=ticker_symbol,
    start=start_date,
    end=end_date,
)

if fetch_err:

    st.error(
        f"Market Data Error: {fetch_err}"
    )

    st.stop()

if data_df is None or data_df.empty:

    st.error(
        "No market data was returned for the "
        "selected period."
    )

    st.stop()


# =============================================================================
# NORMALIZE DATA
# =============================================================================

data_df = data_df.copy()

if isinstance(data_df.columns, pd.MultiIndex):

    data_df.columns = (
        data_df.columns.get_level_values(0)
    )

COLUMN_MAPPING = {
    "Close_Price": "Close",
    "close_price": "Close",
    "CLOSE": "Close",
    "close": "Close",
}

data_df.rename(
    columns=COLUMN_MAPPING,
    inplace=True,
)

if "Close" not in data_df.columns:

    st.error(
        "Market Data Error: "
        "The dataset does not contain a Close column."
    )

    st.write(
        "Available columns:",
        list(data_df.columns),
    )

    st.stop()

data_df["Close"] = pd.to_numeric(
    data_df["Close"],
    errors="coerce",
)

data_df = data_df.dropna(
    subset=["Close"]
)

data_df = data_df.sort_index()

if "Daily_Return" not in data_df.columns:

    data_df["Daily_Return"] = (
        data_df["Close"]
        .pct_change()
        .fillna(0)
    )


# =============================================================================
# STRATEGY EXECUTION
# =============================================================================

try:

    processed_df = execute_strategy(
        data_df,
        strategy_type,
        **strategy_kwargs,
    )

except Exception as strat_err:

    st.error(
        f"Strategy Execution Failure: {str(strat_err)}"
    )

    st.info(
        "Tip: Increase the historical date range "
        "or reduce the indicator window."
    )

    st.stop()

if processed_df is None or processed_df.empty:

    st.error(
        "Strategy returned no processed data."
    )

    st.stop()


# =============================================================================
# PERFORMANCE METRICS
# =============================================================================

try:

    perf_metrics = calculate_metrics(
        processed_df
    )

    chart_df = perf_metrics["df"]

except Exception as met_err:

    st.error(
        f"Metrics Engine Failure: {str(met_err)}"
    )

    st.stop()




# =============================================================================
# HEADER
# =============================================================================

if chart_df.empty:
    st.error(
        "Metrics engine returned empty data."
    )
    st.stop()

start_label = pd.Timestamp(
    chart_df.index[0]
).strftime("%b %Y")

end_label = pd.Timestamp(
    chart_df.index[-1]
).strftime("%b %Y")


st.html(
    f"""
    <div class="terminal-topbar">

        <div>

            <div style="
                font-size:0.75rem;
                text-transform:uppercase;
                color:#64748b;
                margin-bottom:2px;
            ">
                Strategy Backtest • {strategy_type}
            </div>

            <div class="terminal-title-h1">
                {company_name}
            </div>

            <div class="terminal-symbol-meta">
                {display_symbol}
            </div>

        </div>

        <div class="date-range-badge">
            {start_label} — {end_label}
        </div>

    </div>
    """
)


# =============================================================================
# MARKET OVERVIEW
# =============================================================================

curr_sym = (
    "₹"
    if ticker_symbol.endswith(".NS")
    or ticker_symbol.endswith(".BO")
    else "$"
)

chg_cls = (
    "pos-text"
    if perf_metrics["daily_change"] >= 0
    else "neg-text"
)


st.html(
    f"""
    <div class="metric-grid">

        <div class="terminal-card">
            <div class="card-label">
                Latest Close
            </div>

            <div class="card-value">
                {curr_sym}{perf_metrics["latest_price"]:,.2f}
            </div>
        </div>

        <div class="terminal-card">
            <div class="card-label">
                Daily Change
            </div>

            <div class="card-value {chg_cls}">
                {perf_metrics["daily_change"]:+.2f}%
            </div>
        </div>

        <div class="terminal-card">
            <div class="card-label">
                20-Day Volatility
            </div>

            <div class="card-value">
                {perf_metrics["vol_20d"]:.2f}%
            </div>
        </div>

        <div class="terminal-card">
            <div class="card-label">
                Data Points
            </div>

            <div class="card-value">
                {perf_metrics["total_days"]:,}
            </div>
        </div>

    </div>
    """
)


# =============================================================================
# PRICE CHART
# =============================================================================

st.html(
    f"""
    <div class="chart-container-card">
        <div class="chart-title">
            {company_name} — Price & Trade Signals
        </div>
    """
)

fig_price = go.Figure()

fig_price.add_trace(
    go.Scatter(
        x=chart_df.index,
        y=chart_df["Close"],
        mode="lines",
        name="Close Price",
    )
)

if strategy_type == "Moving Average Crossover":

    if "SMA_Short" in chart_df.columns:

        fig_price.add_trace(
            go.Scatter(
                x=chart_df.index,
                y=chart_df["SMA_Short"],
                mode="lines",
                name=f"SMA {strategy_kwargs['short_window']}",
            )
        )

    if "SMA_Long" in chart_df.columns:

        fig_price.add_trace(
            go.Scatter(
                x=chart_df.index,
                y=chart_df["SMA_Long"],
                mode="lines",
                name=f"SMA {strategy_kwargs['long_window']}",
            )
        )

if "Buy_Signal" in chart_df.columns:

    buys = chart_df[
        chart_df["Buy_Signal"].notna()
    ]

    if not buys.empty:

        fig_price.add_trace(
            go.Scatter(
                x=buys.index,
                y=buys["Buy_Signal"],
                mode="markers",
                name="Buy Signal",
                marker=dict(
                    symbol="triangle-up",
                    size=10,
                ),
            )
        )

if "Exit_Signal" in chart_df.columns:

    exits = chart_df[
        chart_df["Exit_Signal"].notna()
    ]

    if not exits.empty:

        fig_price.add_trace(
            go.Scatter(
                x=exits.index,
                y=exits["Exit_Signal"],
                mode="markers",
                name="Exit Signal",
                marker=dict(
                    symbol="triangle-down",
                    size=10,
                ),
            )
        )

fig_price.update_layout(
    height=430,
    margin=dict(
        l=0,
        r=0,
        t=20,
        b=0,
    ),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hovermode="x unified",
    xaxis=dict(
        showgrid=True,
    ),
    yaxis=dict(
        showgrid=True,
        side="right",
    ),
)

st.plotly_chart(
    fig_price,
    use_container_width=True,
    config={
        "displayModeBar": False,
    },
)

st.html("</div>")


# =============================================================================
# RSI CHART
# =============================================================================

if (
    strategy_type == "RSI Mean Reversion"
    and "RSI" in chart_df.columns
):

    st.html(
        """
        <div class="chart-container-card">
            <div class="chart-title">
                Relative Strength Index
            </div>
        """
    )

    fig_rsi = go.Figure()

    fig_rsi.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["RSI"],
            mode="lines",
            name="RSI",
        )
    )

    fig_rsi.add_hline(
        y=strategy_kwargs["overbought"]
    )

    fig_rsi.add_hline(
        y=strategy_kwargs["oversold"]
    )

    fig_rsi.update_layout(
        height=220,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(
            range=[0, 100]
        ),
    )

    st.plotly_chart(
        fig_rsi,
        use_container_width=True,
        config={
            "displayModeBar": False,
        },
    )

    st.html("</div>")


# =============================================================================
# STRATEGY RESULTS
# =============================================================================

strat_cls = (
    "pos-text"
    if perf_metrics["strategy_return"] >= 0
    else "neg-text"
)

mkt_cls = (
    "pos-text"
    if perf_metrics["market_return"] >= 0
    else "neg-text"
)


st.html(
    """
    <div class="chart-title">
        Strategy Backtest Results
    </div>
    """
)


st.html(
    f"""
    <div class="metric-grid">

        <div class="terminal-card">
            <div class="card-label">
                Strategy Return
            </div>

            <div class="card-value {strat_cls}">
                {perf_metrics["strategy_return"]:+.2f}%
            </div>
        </div>

        <div class="terminal-card">
            <div class="card-label">
                Buy & Hold
            </div>

            <div class="card-value {mkt_cls}">
                {perf_metrics["market_return"]:+.2f}%
            </div>
        </div>

        <div class="terminal-card">
            <div class="card-label">
                Maximum Drawdown
            </div>

            <div class="card-value neg-text">
                {perf_metrics["max_drawdown"]:.2f}%
            </div>
        </div>

        <div class="terminal-card">
            <div class="card-label">
                Win Rate
            </div>

            <div class="card-value">
                {perf_metrics["win_rate"]:.2f}%
            </div>
        </div>

    </div>
    """
)


# =============================================================================
# PERFORMANCE CHARTS
# =============================================================================

left_col, right_col = st.columns(2)


with left_col:

    fig_cum = go.Figure()

    fig_cum.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["Cum_Strategy"],
            mode="lines",
            name="Strategy",
        )
    )

    fig_cum.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["Cum_Market"],
            mode="lines",
            name="Buy & Hold",
        )
    )

    fig_cum.update_layout(
        title="Cumulative Performance",
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(
            ticksuffix="%"
        ),
    )

    st.plotly_chart(
        fig_cum,
        use_container_width=True,
    )


with right_col:

    fig_dd = go.Figure()

    fig_dd.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["Drawdown_Pct"],
            mode="lines",
            fill="tozeroy",
            name="Drawdown",
        )
    )

    fig_dd.update_layout(
        title="Strategy Drawdown",
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(
            ticksuffix="%"
        ),
    )

    st.plotly_chart(
        fig_dd,
        use_container_width=True,
    )


# =============================================================================
# RESEARCH SUMMARY
# =============================================================================

st.html(
    """
    <div class="chart-container-card">
        <div class="chart-title">
            Quantitative Research Summary
        </div>
    """
)


if not perf_metrics["has_trades"]:

    perf_text = (
        f"The <b>{strategy_type}</b> strategy generated "
        f"<b>no valid trades</b> during the selected period."
    )

    risk_text = (
        f"The strategy maintained exposure for "
        f"<b>{perf_metrics['active_days']}</b> of "
        f"<b>{perf_metrics['total_days']}</b> sessions."
    )

    signal_text = (
        "Consider selecting a longer historical period "
        "or adjusting the strategy parameters."
    )

else:

    excess = perf_metrics["excess_return"]

    performance_direction = (
        "outperformed"
        if excess >= 0
        else "underperformed"
    )

    perf_text = (
        f"The <b>{strategy_type}</b> strategy returned "
        f"<b>{perf_metrics['strategy_return']:+.2f}%</b> and "
        f"{performance_direction} buy-and-hold by "
        f"<b>{abs(excess):.2f}%</b>."
    )

    risk_text = (
        f"Maximum drawdown reached "
        f"<b>{perf_metrics['max_drawdown']:.2f}%</b>, "
        f"with active exposure across "
        f"<b>{perf_metrics['active_days']}</b> sessions."
    )

    signal_text = (
        f"The strategy achieved a "
        f"<b>{perf_metrics['win_rate']:.2f}%</b> "
        f"positive return rate during active periods."
    )


st.html(
    f"""
    <div class="insight-card">
        <div class="insight-title">
            Performance Attribution
        </div>

        <div class="insight-body">
            {perf_text}
        </div>
    </div>

    <div class="insight-card">
        <div class="insight-title">
            Risk & Drawdown Exposure
        </div>

        <div class="insight-body">
            {risk_text}
        </div>
    </div>

    <div class="insight-card">
        <div class="insight-title">
            Signal Quality
        </div>

        <div class="insight-body">
            {signal_text}
        </div>
    </div>
    """
)

st.html("</div>")


# =============================================================================
# METHODOLOGY
# =============================================================================

with st.expander(
    "Methodology, Limitations & Risk Disclaimers"
):

    st.markdown(
        """
### Look-Ahead Bias Prevention

Strategy returns use lagged execution:

`Strategy Return(t) = Position(t-1) × Asset Return(t)`

This prevents signals from benefiting from information
that would not have been available at execution time.

### Limitations

- Technical indicators and rule-based strategies only.
- Transaction costs, taxes, slippage, and liquidity are excluded.
- Historical performance does not guarantee future results.
- Market data quality depends on the external data provider.
- Results are hypothetical historical backtests.
        """
    )


# =============================================================================
# FOOTER
# =============================================================================

st.html(
    """
    <div style="
        text-align:center;
        font-size:0.76rem;
        color:#64748b;
        margin-top:30px;
        padding-top:15px;
        border-top:1px solid #1e293b;
    ">
        QuantLab is designed for quantitative research and educational
        purposes. Historical performance does not guarantee future results.
        This platform does not constitute investment advice.
    </div>
    """
)