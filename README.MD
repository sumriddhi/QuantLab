# QuantLab

Backtest a moving-average or RSI rule on one listed equity or ETF. Search a company or ticker, pull Yahoo Finance prices, and compare the strategy to buy-and-hold.

The default UI is a **Next.js + shadcn** app. A **Streamlit** page is still available if you only want Python.

---

## Requirements

- **Python 3.11+**
- **Node.js 18+** (for the shadcn UI)
- Internet access (Yahoo Finance)

On many Macs the commands are `python3` and `pip3`, not `pip`.

---

## Run the shadcn app

You need **two terminals**. The frontend talks to the API at `http://127.0.0.1:8000`.

### 1. Clone

```bash
git clone https://github.com/RohanRajpara/QuantLab.git
cd QuantLab
```

### 2. Python API

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn api:app --reload --port 8000
```

### 3. Web UI

```bash
cd web
npm install
npm run dev
```

Open **http://localhost:3000**.

If the page loads but every run fails, the API is not running.

---

## Optional: Streamlit UI

```bash
source .venv/bin/activate
python -m streamlit run app.py
```

---

## Tests

```bash
source .venv/bin/activate
python -m pytest tests/ -q
```

---

## How returns are calculated

Strategy return on day *t* uses the position from day *t−1*:

```text
R_strategy(t) = Position(t-1) × R_asset(t)
```

Prices are split- and dividend-adjusted. London pence quotes are shown in pounds.

---

## Strategies

**Moving average crossover** — long when the short SMA is above the long SMA; flat otherwise.

**RSI mean reversion** — enter below an oversold threshold; exit above an overbought threshold.

---

## Metrics

| Metric | Meaning |
|---|---|
| Strategy return | Compounded strategy P/L over the window |
| Buy & hold | Same window, always long the asset |
| Max drawdown | Worst peak-to-trough decline of the strategy |
| Sharpe | Annualized strategy return / volatility |
| Win rate | Share of *active* days with a positive asset return |
| 20-day vol | Last 20 daily returns, annualized |
| Trades | Number of new entries |

A run with zero trades is not treated as outperformance.

---

## Project layout

```text
QuantLab/
├── api.py                 # FastAPI wrapper for the web UI
├── app.py                 # Optional Streamlit UI
├── company_resolver.py    # Name / ticker → Yahoo symbol
├── data_loader.py         # Adjusted OHLCV
├── strategy.py            # SMA and RSI rules
├── metrics.py             # Returns, risk, trade log
├── requirements.txt
├── tests/
└── web/                   # Next.js + shadcn UI
```

`api.py` imports the research modules. It does not replace them.

---

## Limitations

- Historical results are not a forecast.
- Data quality depends on Yahoo Finance.
- No costs, taxes, slippage, or market impact.
- Single-name, rule-based only. Easy to overfit if you hunt for parameters.

This is a research tool, not investment advice.
