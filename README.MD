# QuantLab — Financial Research Terminal

A modern, institutional-grade quantitative backtesting terminal built with Python and Streamlit. QuantLab facilitates rule-based strategy analysis, performance attribution, and risk profiling across US and Indian equities.

---

## Key Features

- **Company & Ticker Resolution:** Dynamic search resolving company names (e.g., *Apple*, *Reliance Industries*, *Zomato*) or raw ticker symbols (`AAPL`, `RELIANCE.NS`, `SPY`) using Yahoo Finance search infrastructure.
- **Zero Look-Ahead Bias:** Signals evaluated at $T-1$ determine exposure for interval $T$:
  $$\text{Return}_t = \text{Position}_{t-1} \times \text{Asset Return}_t$$
- **Quantitative Strategies:**
  - **Moving Average Crossover:** Dual-SMA trend-following regime.
  - **RSI Mean Reversion:** Wilder's RSI with customizable oversold entry and overbought exit thresholds.
- **Risk & Attribution Metrics:** Cumulative Return, Buy & Hold Benchmark, Maximum Drawdown profile, Active-Exposure Win Rate, and 20-Day Rolling Volatility.
- **Minimalist UI:** High-density dark terminal theme with custom Plotly visualizations and timeframe filters.

---

## Directory Architecture