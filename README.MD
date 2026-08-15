# QuantLab — Financial Research Terminal

A modern quantitative research and backtesting terminal built with **Python** and **Streamlit**. QuantLab enables users to resolve equities, test rule-based trading strategies, compare them against buy-and-hold benchmarks, and analyze performance and risk across **US and Indian markets**.

---

## Problem

Retail investors and aspiring quantitative researchers often rely on spreadsheets, disconnected tools, or ad-hoc scripts to test investment ideas. This creates several problems:

- Testing a strategy across different assets requires repeated manual work.
- Company names and ticker symbols vary across US and Indian markets.
- Naive backtests can accidentally introduce **look-ahead bias**, producing unrealistic results.
- Raw returns alone do not explain risk, drawdowns, volatility, or strategy effectiveness.
- Building an interactive research workflow usually requires combining multiple data, analytics, and visualization tools.

QuantLab addresses these challenges by providing a single interface for **asset discovery, strategy backtesting, benchmark comparison, and risk analysis**.

---

## Solution

QuantLab is an interactive financial research terminal that converts a trading idea into a structured backtesting workflow:

**Search Company or Ticker → Resolve Symbol → Fetch Historical Data → Generate Signals → Shift Positions → Calculate Strategy Returns → Analyze Performance & Risk**

The backtesting engine is designed to avoid look-ahead bias by using the previous period's position to determine the current period's strategy return:

$$
\text{Strategy Return}_t = \text{Position}_{t-1} \times \text{Asset Return}_t
$$

This allows users to evaluate strategies using information that would have been available at the time of the trade.

---

## Architecture

```text
                 ┌─────────────────────────┐
                 │     Streamlit UI        │
                 │  Inputs & Visualization │
                 └────────────┬────────────┘
                              │
                              ▼
                 ┌─────────────────────────┐
                 │   Company Resolver      │
                 │ Name / Ticker → Symbol  │
                 └────────────┬────────────┘
                              │
                              ▼
                 ┌─────────────────────────┐
                 │      Data Loader        │
                 │ Historical Market Data  │
                 └────────────┬────────────┘
                              │
                              ▼
                 ┌─────────────────────────┐
                 │    Strategy Engine      │
                 │ SMA / RSI Signals       │
                 └────────────┬────────────┘
                              │
                              ▼
                 ┌─────────────────────────┐
                 │     Backtest Engine     │
                 │ Shifted Positions       │
                 │ Strategy Returns        │
                 └────────────┬────────────┘
                              │
                              ▼
                 ┌─────────────────────────┐
                 │    Metrics & Risk       │
                 │ Returns / Drawdown /    │
                 │ Volatility / Win Rate   │
                 └────────────┬────────────┘
                              │
                              ▼
                 ┌─────────────────────────┐
                 │    Plotly Dashboard     │
                 │ Charts & Attribution    │
                 └─────────────────────────┘
```

### Core Modules

| Module | Responsibility |
|---|---|
| `app.py` | Streamlit application, user interaction, and dashboard orchestration |
| `company_resolver.py` | Resolves company names and ticker symbols |
| `data_loader.py` | Fetches and prepares historical market data |
| `strategy.py` | Generates trading signals and strategy positions |
| `metrics.py` | Calculates performance, attribution, and risk metrics |

---

## Features

### Company & Ticker Resolution

Search using either a company name or ticker symbol. QuantLab supports examples such as:

- `Apple` → `AAPL`
- `Reliance Industries` → `RELIANCE.NS`
- `Zomato` → Indian market symbol resolution
- `SPY` → Direct ticker input

The resolver uses Yahoo Finance search infrastructure to simplify asset discovery across supported markets.

### Historical Market Data

Historical price data is retrieved and prepared for quantitative analysis, allowing strategies to be tested over user-selected periods.

### Bias-Aware Backtesting

Signals generated at **T−1** determine the exposure used for returns during **T**. This prevents the strategy from unrealistically trading on information from the same period.

### Interactive Terminal Interface

The Streamlit dashboard provides:

- Strategy selection
- Parameter customization
- Timeframe filters
- Performance comparison
- Risk analytics
- Interactive Plotly visualizations

### US & Indian Equity Coverage

The application is designed to work with both US and Indian equities supported through Yahoo Finance ticker infrastructure.

---

## Strategies

### 1. Moving Average Crossover

A trend-following strategy based on two Simple Moving Averages (SMAs).

- **Long / active exposure:** Short-term SMA moves above the long-term SMA.
- **Exit / reduced exposure:** Short-term SMA moves below the long-term SMA.

This strategy is intended to capture persistent market trends while reducing exposure during weaker regimes.

### 2. RSI Mean Reversion

A mean-reversion strategy based on **Wilder's Relative Strength Index (RSI)**.

- Enter when RSI reaches a configurable **oversold** threshold.
- Exit when RSI reaches a configurable **overbought** threshold.
- Thresholds can be customized to test different trading assumptions.

This approach attempts to identify periods where price momentum may have moved to an extreme and subsequently mean-revert.

---

## Metrics

QuantLab evaluates more than just total returns.

| Metric | What it Measures |
|---|---|
| **Cumulative Return** | Total growth of the strategy over the selected period |
| **Buy & Hold Return** | Benchmark performance from continuously holding the asset |
| **Maximum Drawdown** | Largest peak-to-trough decline during the backtest |
| **Active-Exposure Win Rate** | Percentage of profitable periods while the strategy is actively exposed |
| **20-Day Rolling Volatility** | Short-term variation in returns over a rolling 20-day window |
| **Strategy vs Benchmark** | Relative performance of the rules-based strategy against buy-and-hold |

Together, these metrics help distinguish a high-return strategy from one that may also involve significant risk or drawdowns.

---

## Limitations

QuantLab is a research and educational backtesting tool and has several important limitations:

- **Historical performance does not guarantee future results.**
- Results depend on the accuracy and availability of Yahoo Finance data.
- The current backtests may not fully model **transaction costs, brokerage fees, taxes, bid-ask spreads, or market impact**.
- Strategies are rule-based and do not currently incorporate portfolio optimization or multi-asset allocation.
- Parameter optimization can introduce **overfitting** if evaluated only on historical data.
- The tool is designed for research and should not be interpreted as personalized financial or investment advice.

---

## Tech Stack

### Application & Data

- **Python** — Core application and quantitative logic
- **Streamlit** — Interactive web application and dashboard
- **yfinance** — Market data access and ticker infrastructure
- **Requests** — HTTP requests and search integration

### Data & Quantitative Analysis

- **Pandas** — Time-series manipulation and data processing
- **NumPy** — Numerical computation

### Visualization

- **Plotly** — Interactive performance, drawdown, and risk visualizations

---

## Project Structure

```text
QuantLab/
│
├── app.py                 # Streamlit application
├── company_resolver.py    # Company and ticker resolution
├── data_loader.py         # Historical market data retrieval
├── strategy.py            # Trading strategy logic
├── metrics.py             # Performance and risk calculations
├── requirements.txt       # Python dependencies
└── README.MD              # Project documentation
```

---

## Running Locally

### 1. Clone the repository

```bash
git clone https://github.com/RohanRajpara/QuantLab.git
cd QuantLab
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run QuantLab

```bash
streamlit run app.py
```

The application will start locally and can be accessed through the Streamlit URL shown in your terminal.

---

## Disclaimer

QuantLab is built for **financial research, quantitative experimentation, and educational purposes**. It does not provide financial advice or recommendations to buy or sell securities.
