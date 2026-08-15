"""QuantLab — strategy backtesting for listed equities and ETFs."""

import datetime
import html
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import company_resolver
import data_loader
import metrics
import strategy


st.set_page_config(
    page_title="QuantLab",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      @import url("https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@450;500&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&family=Source+Serif+4:opsz,wght@8..60,560;8..60,650&display=swap");

      html, body, .stApp, [data-testid="stAppViewContainer"] {
        background: #f3efe6;
        color: #1c1915;
        font-family: "IBM Plex Sans", ui-sans-serif, sans-serif;
      }

      .block-container {
        padding-top: 1.35rem !important;
        padding-bottom: 2.4rem !important;
        max-width: 1080px;
      }

      [data-testid="stHeader"] { background: transparent; }
      [data-testid="stToolbar"],
      [data-testid="stHeaderActionElements"],
      .stAppDeployButton,
      #MainMenu,
      footer { display: none !important; }

      [data-testid="stSidebar"] {
        background: #ebe6db;
      }
      [data-testid="stSidebar"] > div:first-child {
        background: #ebe6db;
        border-right: 1px solid #d4cec0;
      }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        margin-bottom: 0.2rem;
      }

      .ql-brand {
        font-family: "Source Serif 4", Georgia, serif;
        font-size: 1.35rem;
        font-weight: 650;
        letter-spacing: -0.02em;
        margin: 0.15rem 0 1.1rem;
        color: #1c1915;
      }

      .ql-head {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        gap: 1.5rem;
        padding-bottom: 0.85rem;
        border-bottom: 1px solid #1c1915;
      }
      .ql-name {
        font-family: "Source Serif 4", Georgia, serif;
        font-size: 2.05rem;
        font-weight: 650;
        letter-spacing: -0.025em;
        line-height: 1.12;
        margin: 0;
      }
      .ql-meta {
        margin-top: 0.35rem;
        color: #6b6459;
        font-size: 0.92rem;
      }
      .ql-range {
        font-family: "IBM Plex Mono", ui-monospace, monospace;
        font-size: 0.78rem;
        color: #6b6459;
        white-space: nowrap;
        padding-bottom: 0.2rem;
      }

      .ql-strip {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        margin: 0 0 1.15rem;
        border-bottom: 1px solid #d4cec0;
      }
      .ql-cell {
        padding: 0.72rem 0.9rem 0.78rem 0;
        border-right: 1px solid #e0dacd;
      }
      .ql-cell:nth-child(4n) { border-right: none; }
      .ql-cell:nth-child(n+5) { border-top: 1px solid #e0dacd; }
      .ql-label {
        font-size: 0.7rem;
        color: #6b6459;
        margin-bottom: 0.18rem;
      }
      .ql-num {
        font-family: "IBM Plex Mono", ui-monospace, monospace;
        font-size: 1.08rem;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.02em;
      }
      .ql-up { color: #1f6b4a; }
      .ql-down { color: #a33b32; }
      .ql-note {
        color: #6b6459;
        font-size: 0.9rem;
        margin: 0 0 0.9rem;
      }

      .stTabs [data-baseweb="tab-list"] {
        gap: 1.4rem;
        border-bottom: 1px solid #d4cec0;
      }
      .stTabs [data-baseweb="tab"] {
        background: transparent;
        padding: 0.35rem 0 0.55rem;
        font-size: 0.95rem;
      }
      .stTabs [data-baseweb="tab-highlight"] {
        background-color: #1c1915;
      }
      .stTabs [data-baseweb="tab-border"] { display: none; }

      [data-testid="stExpander"] {
        background: transparent;
        border: none;
        border-top: 1px solid #d4cec0;
      }

      @media (max-width: 840px) {
        .ql-head { flex-direction: column; align-items: flex-start; gap: 0.4rem; }
        .ql-strip { grid-template-columns: repeat(2, 1fr); }
        .ql-cell:nth-child(4n) { border-right: 1px solid #e0dacd; }
        .ql-cell:nth-child(2n) { border-right: none; }
        .ql-cell:nth-child(n+3) { border-top: 1px solid #e0dacd; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

CURRENCY_SYMBOLS = {
    "USD": "$",
    "INR": "₹",
    "GBP": "£",
    "EUR": "€",
    "JPY": "¥",
    "HKD": "HK$",
    "CHF": "CHF ",
    "CAD": "C$",
    "AUD": "A$",
    "KRW": "₩",
    "BRL": "R$",
    "CNY": "CN¥",
    "SGD": "S$",
    "MXN": "MX$",
    "ZAR": "R",
    "SEK": "kr",
    "NOK": "kr",
    "DKK": "kr",
    "TWD": "NT$",
    "ILS": "₪",
}

CHART_LAYOUT = dict(
    template="plotly_white",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#6b6459", size=11, family="IBM Plex Sans, sans-serif"),
    margin=dict(l=4, r=8, t=36, b=4),
    hovermode="x unified",
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        x=0,
        bgcolor="rgba(0,0,0,0)",
        font=dict(size=11),
    ),
    xaxis=dict(showgrid=True, gridcolor="#e4ddd0", zeroline=False, linecolor="#d4cec0"),
    yaxis=dict(
        showgrid=True,
        gridcolor="#e4ddd0",
        zeroline=False,
        side="right",
        linecolor="#d4cec0",
    ),
)

PRICE = "#1c1915"
SMA_SHORT = "#3d5a80"
SMA_LONG = "#b06d2a"
BUY = "#1f6b4a"
EXIT = "#a33b32"
STRATEGY = "#1c1915"
BENCHMARK = "#8a8378"
DRAWDOWN = "#a33b32"
RSI_LINE = "#3d4a3c"

PLOT_CONFIG = {"displayModeBar": False, "responsive": True}


@st.cache_data(ttl=3600, show_spinner=False)
def resolve_asset(query: str) -> Dict[str, Any]:
    return company_resolver.resolve_company_or_ticker(query)


@st.cache_data(ttl=3600, show_spinner="Loading prices…")
def fetch_market_data(
    ticker: str,
    start: datetime.date,
    end: datetime.date,
) -> pd.DataFrame:
    return data_loader.load_market_data(ticker, start, end)


def currency_symbol(code: str) -> str:
    return CURRENCY_SYMBOLS.get(code, f"{code} ")


def tone_class(value: float, invert: bool = False) -> str:
    if value > 0:
        return "ql-down" if invert else "ql-up"
    if value < 0:
        return "ql-up" if invert else "ql-down"
    return ""


def metric_strip(cells: List[Tuple[str, str, str]]) -> str:
    parts = []
    for label, value, tone in cells:
        cls = f"ql-num {tone}".strip()
        parts.append(
            "<div class='ql-cell'>"
            f"<div class='ql-label'>{html.escape(label)}</div>"
            f"<div class='{cls}'>{html.escape(value)}</div>"
            "</div>"
        )
    return "<div class='ql-strip'>" + "".join(parts) + "</div>"


def apply_chart_layout(fig: go.Figure, height: int, **extra) -> go.Figure:
    layout = {**CHART_LAYOUT, "height": height}
    for axis in ("xaxis", "yaxis"):
        if axis in extra:
            layout[axis] = {**CHART_LAYOUT.get(axis, {}), **extra.pop(axis)}
    layout.update(extra)
    fig.update_layout(**layout)
    return fig


def run_strategy(df: pd.DataFrame, strategy_type: str, params: Dict[str, int]) -> pd.DataFrame:
    if strategy_type == "Moving Average Crossover":
        return strategy.run_moving_average_crossover(
            df,
            short_window=params["short_window"],
            long_window=params["long_window"],
        )
    return strategy.run_rsi_mean_reversion(
        df,
        rsi_period=params["rsi_period"],
        oversold=params["oversold"],
        overbought=params["overbought"],
    )


def price_figure(
    chart_df: pd.DataFrame,
    strategy_type: str,
    params: Dict[str, int],
) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["Close"],
            name="Close",
            mode="lines",
            line=dict(color=PRICE, width=1.4),
        )
    )

    if strategy_type == "Moving Average Crossover":
        if "SMA_Short" in chart_df.columns:
            fig.add_trace(
                go.Scatter(
                    x=chart_df.index,
                    y=chart_df["SMA_Short"],
                    name=f"SMA {params['short_window']}",
                    mode="lines",
                    line=dict(color=SMA_SHORT, width=1.1),
                )
            )
        if "SMA_Long" in chart_df.columns:
            fig.add_trace(
                go.Scatter(
                    x=chart_df.index,
                    y=chart_df["SMA_Long"],
                    name=f"SMA {params['long_window']}",
                    mode="lines",
                    line=dict(color=SMA_LONG, width=1.1),
                )
            )

    if "Buy_Signal" in chart_df.columns:
        buys = chart_df[chart_df["Buy_Signal"].notna()]
        if not buys.empty:
            fig.add_trace(
                go.Scatter(
                    x=buys.index,
                    y=buys["Buy_Signal"],
                    name="Buy",
                    mode="markers",
                    marker=dict(symbol="triangle-up", size=9, color=BUY),
                )
            )

    if "Exit_Signal" in chart_df.columns:
        exits = chart_df[chart_df["Exit_Signal"].notna()]
        if not exits.empty:
            fig.add_trace(
                go.Scatter(
                    x=exits.index,
                    y=exits["Exit_Signal"],
                    name="Exit",
                    mode="markers",
                    marker=dict(symbol="triangle-down", size=9, color=EXIT),
                )
            )

    return apply_chart_layout(fig, 420)


def rsi_figure(chart_df: pd.DataFrame, params: Dict[str, int]) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["RSI"],
            name="RSI",
            mode="lines",
            line=dict(color=RSI_LINE, width=1.3),
        )
    )
    fig.add_hline(y=params["overbought"], line=dict(color=EXIT, width=1, dash="dot"))
    fig.add_hline(y=params["oversold"], line=dict(color=BUY, width=1, dash="dot"))
    return apply_chart_layout(fig, 220, yaxis=dict(range=[0, 100]))


def equity_figure(chart_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["Cum_Strategy"],
            name="Strategy",
            mode="lines",
            line=dict(color=STRATEGY, width=1.5),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["Cum_Market"],
            name="Buy & hold",
            mode="lines",
            line=dict(color=BENCHMARK, width=1.3),
        )
    )
    return apply_chart_layout(fig, 320, yaxis=dict(ticksuffix="%"))


def drawdown_figure(chart_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=chart_df.index,
            y=chart_df["Drawdown_Pct"],
            name="Drawdown",
            mode="lines",
            fill="tozeroy",
            line=dict(color=DRAWDOWN, width=1.2),
            fillcolor="rgba(163, 59, 50, 0.14)",
        )
    )
    return apply_chart_layout(fig, 320, yaxis=dict(ticksuffix="%"))


today = datetime.date.today()
default_start = today - datetime.timedelta(days=365 * 3)

with st.sidebar:
    st.markdown('<p class="ql-brand">QuantLab</p>', unsafe_allow_html=True)

    query = st.text_input(
        "Company or ticker",
        value="AAPL",
        placeholder="AAPL, Reliance, SPY",
    )

    resolved: Optional[Dict[str, Any]] = None
    if query.strip():
        resolved = resolve_asset(query.strip())
        status = str(resolved.get("status", "invalid")).lower()
        if status == "valid":
            st.caption(
                f"{resolved.get('ticker')} · {resolved.get('exchange')} · "
                f"{resolved.get('currency', 'USD')}"
            )
        elif status == "private":
            st.warning(resolved.get("message", "That company is private."))
        else:
            st.error(resolved.get("message", "Could not resolve that name."))
    else:
        st.caption("Enter a listed company or ticker.")

    from_col, to_col = st.columns(2)
    with from_col:
        start_date = st.date_input(
            "From",
            value=default_start,
            min_value=datetime.date(1990, 1, 1),
            max_value=today,
        )
    with to_col:
        end_date = st.date_input(
            "To",
            value=today,
            min_value=datetime.date(1990, 1, 1),
            max_value=today,
        )

    strategy_type = st.selectbox(
        "Strategy",
        ["Moving Average Crossover", "RSI Mean Reversion"],
    )

    params: Dict[str, int] = {}
    params_ok = True

    if strategy_type == "Moving Average Crossover":
        short_col, long_col = st.columns(2)
        with short_col:
            short_w = st.number_input("Short SMA", min_value=3, max_value=150, value=20, step=1)
        with long_col:
            long_w = st.number_input("Long SMA", min_value=5, max_value=300, value=50, step=1)
        if short_w >= long_w:
            st.error("Short SMA must be below the long SMA.")
            params_ok = False
        params = {"short_window": int(short_w), "long_window": int(long_w)}
    else:
        rsi_p = st.number_input("RSI period", min_value=2, max_value=50, value=14, step=1)
        over_col, under_col = st.columns(2)
        with over_col:
            oversold = st.number_input("Oversold", min_value=5, max_value=45, value=30, step=5)
        with under_col:
            overbought = st.number_input("Overbought", min_value=55, max_value=95, value=70, step=5)
        if oversold >= overbought:
            st.error("Oversold must be below overbought.")
            params_ok = False
        params = {
            "rsi_period": int(rsi_p),
            "oversold": int(oversold),
            "overbought": int(overbought),
        }

if start_date >= end_date:
    st.error("Start date must be before the end date.")
    st.stop()

if not resolved or resolved.get("status") != "valid" or not params_ok:
    st.info("Pick a listed ticker and valid parameters to run a backtest.")
    st.stop()

ticker = resolved["ticker"]
company_name = resolved.get("company_name") or ticker
currency = resolved.get("currency") or "USD"

try:
    raw_df = fetch_market_data(ticker, start_date, end_date)
    price_df, currency = data_loader.normalize_quote_currency(raw_df, currency)
except Exception as exc:
    st.error(str(exc))
    st.stop()

if price_df.empty or "Close" not in price_df.columns:
    st.error("No close prices in that range.")
    st.stop()

try:
    processed = run_strategy(price_df, strategy_type, params)
    perf = metrics.compute_performance_metrics(processed)
    chart_df = perf["df"]
    trades = metrics.build_trade_log(processed)
except Exception as exc:
    st.error(str(exc))
    st.caption("Widen the date range or shorten the indicator windows.")
    st.stop()

symbol = currency_symbol(currency)
start_label = pd.Timestamp(chart_df.index[0]).strftime("%d %b %Y")
end_label = pd.Timestamp(chart_df.index[-1]).strftime("%d %b %Y")

st.markdown(
    f"""
    <div class="ql-head">
      <div>
        <h1 class="ql-name">{html.escape(str(company_name))}</h1>
        <div class="ql-meta">
          {html.escape(str(ticker))} · {html.escape(str(resolved.get("exchange")))} ·
          {html.escape(str(currency))} · {html.escape(strategy_type)}
        </div>
      </div>
      <div class="ql-range">{html.escape(start_label)} – {html.escape(end_label)}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    metric_strip(
        [
            (
                "Last",
                f"{symbol}{perf['latest_price']:,.2f}  {perf['daily_change']:+.2f}%",
                tone_class(perf["daily_change"]),
            ),
            ("Strategy", f"{perf['strategy_return']:+.1f}%", tone_class(perf["strategy_return"])),
            ("Buy & hold", f"{perf['market_return']:+.1f}%", tone_class(perf["market_return"])),
            ("Drawdown", f"{perf['max_drawdown']:.1f}%", "ql-down"),
            ("Sharpe", f"{perf['sharpe']:.2f}", tone_class(perf["sharpe"])),
            ("Win rate", f"{perf['win_rate']:.1f}%", ""),
            ("Trades", f"{perf['trade_count']}", ""),
            ("20-day vol", f"{perf['vol_20d']:.1f}%", ""),
        ]
    ),
    unsafe_allow_html=True,
)

if not perf["has_trades"]:
    st.markdown(
        f"<p class='ql-note'>{html.escape(perf['no_trade_reason'] or 'No trades in this window.')}</p>",
        unsafe_allow_html=True,
    )
elif not perf["valid_performance_comparison"]:
    st.markdown(
        "<p class='ql-note'>Not enough active days to compare against buy-and-hold.</p>",
        unsafe_allow_html=True,
    )

price_tab, performance_tab, trades_tab = st.tabs(["Price", "Performance", "Trades"])

with price_tab:
    st.plotly_chart(
        price_figure(chart_df, strategy_type, params),
        use_container_width=True,
        config=PLOT_CONFIG,
    )
    if strategy_type == "RSI Mean Reversion" and "RSI" in chart_df.columns:
        st.plotly_chart(
            rsi_figure(chart_df, params),
            use_container_width=True,
            config=PLOT_CONFIG,
        )

with performance_tab:
    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            equity_figure(chart_df),
            use_container_width=True,
            config=PLOT_CONFIG,
        )
    with right:
        st.plotly_chart(
            drawdown_figure(chart_df),
            use_container_width=True,
            config=PLOT_CONFIG,
        )
    st.markdown(
        f"<p class='ql-note'>Exposed {perf['active_days']} of {perf['total_days']} "
        f"sessions ({perf['market_exposure']:.1f}%). "
        "Yesterday’s position on today’s move. No costs or slippage.</p>",
        unsafe_allow_html=True,
    )

with trades_tab:
    if trades.empty:
        st.caption("No completed or open trades to list.")
    else:
        display = trades.copy()
        display["Entry"] = pd.to_datetime(display["Entry"]).dt.strftime("%Y-%m-%d")
        display["Exit"] = display["Exit"].map(
            lambda value: value if value == "Open" else pd.Timestamp(value).strftime("%Y-%m-%d")
        )
        st.dataframe(
            display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Entry price": st.column_config.NumberColumn(format=f"{symbol}%.2f"),
                "Exit price": st.column_config.NumberColumn(format=f"{symbol}%.2f"),
                "Return %": st.column_config.NumberColumn(format="%+.2f%%"),
            },
        )

with st.expander("How returns are calculated"):
    st.markdown(
        """
Strategy return on day *t* uses the position from day *t−1*:

`R_strategy(t) = Position(t-1) × R_asset(t)`

Prices are split- and dividend-adjusted. London pence quotes are shown in pounds.
This is a research backtest, not advice.
        """
    )
