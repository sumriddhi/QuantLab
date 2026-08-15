"""HTTP API for the shadcn frontend. Does not change the research modules."""

from __future__ import annotations

import math
from datetime import date
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import company_resolver
import data_loader
import metrics
import strategy

app = FastAPI(title="QuantLab")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class BacktestRequest(BaseModel):
    query: str = Field(min_length=1)
    start: date
    end: date
    strategy: str = "ma"
    short_window: int = 20
    long_window: int = 50
    rsi_period: int = 14
    oversold: int = 30
    overbought: int = 70


def _iso(value: Any) -> str:
    if value == "Open" or value is None:
        return "Open"
    return pd.Timestamp(value).strftime("%Y-%m-%d")


def _num(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/api/backtest")
def run_backtest(body: BacktestRequest) -> Dict[str, Any]:
    if body.start >= body.end:
        raise HTTPException(400, "Start date must be before the end date.")

    resolved = company_resolver.resolve_company_or_ticker(body.query.strip())
    status = str(resolved.get("status", "invalid")).lower()
    if status != "valid":
        raise HTTPException(400, resolved.get("message") or "Could not resolve that name.")

    ticker = resolved["ticker"]
    currency = resolved.get("currency") or "USD"

    try:
        raw = data_loader.load_market_data(ticker, body.start, body.end)
        price_df, currency = data_loader.normalize_quote_currency(raw, currency)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc

    if price_df.empty or "Close" not in price_df.columns:
        raise HTTPException(400, "No close prices in that range.")

    try:
        if body.strategy == "rsi":
            processed = strategy.run_rsi_mean_reversion(
                price_df,
                rsi_period=body.rsi_period,
                oversold=body.oversold,
                overbought=body.overbought,
            )
        else:
            processed = strategy.run_moving_average_crossover(
                price_df,
                short_window=body.short_window,
                long_window=body.long_window,
            )
        perf = metrics.compute_performance_metrics(processed)
        trades = metrics.build_trade_log(processed)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc

    chart_df = perf["df"]
    series: List[Dict[str, Any]] = []
    for stamp, row in chart_df.iterrows():
        point: Dict[str, Any] = {
            "date": _iso(stamp),
            "close": _num(row.get("Close")),
            "cumStrategy": _num(row.get("Cum_Strategy")),
            "cumMarket": _num(row.get("Cum_Market")),
            "drawdown": _num(row.get("Drawdown_Pct")),
        }
        if "SMA_Short" in chart_df.columns:
            point["smaShort"] = _num(row.get("SMA_Short"))
        if "SMA_Long" in chart_df.columns:
            point["smaLong"] = _num(row.get("SMA_Long"))
        if "RSI" in chart_df.columns:
            point["rsi"] = _num(row.get("RSI"))
        series.append(point)

    signals: List[Dict[str, Any]] = []
    if "Buy_Signal" in chart_df.columns:
        for stamp, price in chart_df["Buy_Signal"].dropna().items():
            signals.append({"date": _iso(stamp), "type": "buy", "price": float(price)})
    if "Exit_Signal" in chart_df.columns:
        for stamp, price in chart_df["Exit_Signal"].dropna().items():
            signals.append({"date": _iso(stamp), "type": "exit", "price": float(price)})

    trade_rows = []
    for _, trade in trades.iterrows():
        trade_rows.append(
            {
                "entry": _iso(trade["Entry"]),
                "entryPrice": float(trade["Entry price"]),
                "exit": _iso(trade["Exit"]),
                "exitPrice": float(trade["Exit price"]),
                "returnPct": float(trade["Return %"]),
            }
        )

    return {
        "asset": {
            "ticker": ticker,
            "companyName": resolved.get("company_name") or ticker,
            "exchange": resolved.get("exchange") or "MARKET",
            "currency": currency,
            "displaySymbol": resolved.get("display_symbol") or ticker,
        },
        "metrics": {
            "latestPrice": perf["latest_price"],
            "dailyChange": perf["daily_change"],
            "strategyReturn": perf["strategy_return"],
            "marketReturn": perf["market_return"],
            "maxDrawdown": perf["max_drawdown"],
            "sharpe": perf["sharpe"],
            "winRate": perf["win_rate"],
            "tradeCount": perf["trade_count"],
            "vol20d": perf["vol_20d"],
            "activeDays": perf["active_days"],
            "totalDays": perf["total_days"],
            "marketExposure": perf["market_exposure"],
            "hasTrades": perf["has_trades"],
            "noTradeReason": perf["no_trade_reason"],
        },
        "series": series,
        "signals": signals,
        "trades": trade_rows,
        "range": {
            "start": series[0]["date"] if series else str(body.start),
            "end": series[-1]["date"] if series else str(body.end),
        },
    }
