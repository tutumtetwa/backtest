from functools import lru_cache

import pandas as pd
import yfinance as yf
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from engine.backtest import run_backtest
from routers.common import MAX_CACHED_WINDOWS, check_range, clean_symbol, parse_day, rate_limit, server_error

router = APIRouter()

STRATEGIES = [
    {
        "id": "ict_order_block",
        "name": "ICT Order Block",
        "description": "Identifies the last bearish candle before a 3-bar bullish impulse (institutional footprint). Enters long on retracement into the order block zone.",
        "best_use_case": "NQ, ES, GC — indices and commodities with strong institutional flow.",
        "params": [
            {"name": "lookback", "label": "Lookback Bars", "type": "int", "default": 20, "min": 5, "max": 60},
            {"name": "impulse_bars", "label": "Impulse Bars", "type": "int", "default": 3, "min": 2, "max": 6},
        ],
    },
    {
        "id": "ict_fvg",
        "name": "ICT Fair Value Gap",
        "description": "Detects 3-candle imbalance zones where price skipped over a range. Enters long when price retraces into the gap — a core ICT concept for precision entries.",
        "best_use_case": "NQ, ES — liquid indices where price often fills imbalances.",
        "params": [
            {"name": "min_gap_pct", "label": "Min Gap Size (%)", "type": "float", "default": 0.15, "min": 0.05, "max": 2.0},
            {"name": "max_active_fvgs", "label": "Max Active FVGs", "type": "int", "default": 5, "min": 1, "max": 20},
        ],
    },
    {
        "id": "ema_pullback",
        "name": "Triple EMA Pullback",
        "description": "Uses 9/21/50 EMA alignment to confirm trend, then buys pullbacks to the mid EMA. One of the highest-performing setups on trending indices.",
        "best_use_case": "NQ, ES, SPY — strong trending markets.",
        "params": [
            {"name": "fast_ema", "label": "Fast EMA", "type": "int", "default": 9, "min": 3, "max": 50},
            {"name": "mid_ema", "label": "Mid EMA", "type": "int", "default": 21, "min": 5, "max": 100},
            {"name": "slow_ema", "label": "Slow EMA", "type": "int", "default": 50, "min": 10, "max": 200},
        ],
    },
    {
        "id": "breakout",
        "name": "N-Day Breakout (Turtle Trading)",
        "description": "Buys when price closes above the highest high of the last N days. Exits on a shorter-period low. Historically one of the best-performing systematic strategies on commodities and indices.",
        "best_use_case": "GC (Gold), NQ, ES — trending instruments over multi-week periods.",
        "params": [
            {"name": "period", "label": "Entry Breakout Period", "type": "int", "default": 20, "min": 5, "max": 100},
            {"name": "exit_period", "label": "Exit Period", "type": "int", "default": 10, "min": 3, "max": 50},
        ],
    },
    {
        "id": "sma_crossover",
        "name": "SMA Crossover",
        "description": "Buy when the fast SMA crosses above the slow SMA, sell when it crosses below.",
        "best_use_case": "Trending markets with clear directional momentum.",
        "params": [
            {"name": "fast_period", "label": "Fast Period", "type": "int", "default": 10, "min": 2, "max": 200},
            {"name": "slow_period", "label": "Slow Period", "type": "int", "default": 30, "min": 5, "max": 500},
        ],
    },
    {
        "id": "ema_crossover",
        "name": "EMA Crossover",
        "description": "Like SMA crossover but uses Exponential Moving Averages which react faster to price changes.",
        "best_use_case": "Fast-moving markets where responsiveness matters.",
        "params": [
            {"name": "fast_period", "label": "Fast Period", "type": "int", "default": 9, "min": 2, "max": 200},
            {"name": "slow_period", "label": "Slow Period", "type": "int", "default": 21, "min": 5, "max": 500},
        ],
    },
    {
        "id": "rsi_oversold",
        "name": "RSI Oversold/Overbought",
        "description": "Buy when RSI drops below oversold threshold, sell when it rises above overbought threshold.",
        "best_use_case": "Range-bound or mean-reverting markets.",
        "params": [
            {"name": "period", "label": "RSI Period", "type": "int", "default": 14, "min": 2, "max": 100},
            {"name": "oversold_threshold", "label": "Oversold Level", "type": "float", "default": 30, "min": 5, "max": 49},
            {"name": "overbought_threshold", "label": "Overbought Level", "type": "float", "default": 70, "min": 51, "max": 95},
        ],
    },
    {
        "id": "macd",
        "name": "MACD",
        "description": "Buy when MACD line crosses above the signal line, sell on cross below.",
        "best_use_case": "Identifying momentum shifts in trending markets.",
        "params": [
            {"name": "fast", "label": "Fast EMA", "type": "int", "default": 12, "min": 2, "max": 100},
            {"name": "slow", "label": "Slow EMA", "type": "int", "default": 26, "min": 5, "max": 200},
            {"name": "signal", "label": "Signal Period", "type": "int", "default": 9, "min": 2, "max": 50},
        ],
    },
    {
        "id": "bollinger_bands",
        "name": "Bollinger Bands",
        "description": "Buy when price touches the lower band (oversold), sell when it touches the upper band (overbought).",
        "best_use_case": "Volatility-based mean reversion in sideways markets.",
        "params": [
            {"name": "period", "label": "Period", "type": "int", "default": 20, "min": 5, "max": 200},
            {"name": "std_dev", "label": "Std Deviations", "type": "float", "default": 2.0, "min": 0.5, "max": 4.0},
        ],
    },
]


class BacktestRequest(BaseModel):
    symbol: str = Field(max_length=16)
    from_date: str
    to_date: str
    strategy_type: str = Field(max_length=40)
    params: dict = {}
    initial_capital: float = Field(10000.0, ge=1, le=1_000_000_000)
    commission_per_trade: float = Field(1.0, ge=0, le=10_000)


STRATEGY_BY_ID = {s["id"]: s for s in STRATEGIES}


def _clean_params(strategy_id: str, raw: dict) -> dict:
    """Keep only the strategy's own parameters, defaulted and clamped to their allowed range."""
    spec = STRATEGY_BY_ID.get(strategy_id)
    if not spec:
        raise HTTPException(status_code=422, detail=f"Unknown strategy: {strategy_id}")
    out = {}
    for p in spec["params"]:
        value = raw.get(p["name"], p["default"]) if isinstance(raw, dict) else p["default"]
        try:
            value = float(value)
        except (TypeError, ValueError, OverflowError):
            raise HTTPException(status_code=422, detail=f"{p['label']} must be a number")
        if not p["min"] <= value <= p["max"]:
            raise HTTPException(status_code=422, detail=f"{p['label']} must be between {p['min']} and {p['max']}")
        out[p["name"]] = int(value) if p["type"] == "int" else value
    return out


@lru_cache(maxsize=MAX_CACHED_WINDOWS)
def _fetch_ohlcv_cached(symbol: str, from_date: str, to_date: str) -> tuple:
    df = yf.Ticker(symbol).history(start=from_date, end=to_date, interval="1d", auto_adjust=True)
    return tuple(
        (ts.strftime("%Y-%m-%d"), float(r["Open"]), float(r["High"]), float(r["Low"]), float(r["Close"]), int(r["Volume"]))
        for ts, r in df.iterrows()
    )


def _fetch_ohlcv(symbol: str, from_date: str, to_date: str) -> list:
    try:
        rows = _fetch_ohlcv_cached(symbol, from_date, to_date)
    except Exception as e:
        raise server_error("Fetching market data", e)
    if not rows:
        raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
    return [{"time": t, "open": round(o, 4), "high": round(h, 4), "low": round(l, 4), "close": round(c, 4), "volume": v}
            for t, o, h, l, c, v in rows]


@router.get("/strategies")
def get_strategies():
    return {"strategies": STRATEGIES}


@router.post("/run")
def run_backtest_endpoint(req: BacktestRequest, request: Request):
    rate_limit(request)
    symbol = clean_symbol(req.symbol)
    start, end = parse_day(req.from_date, "From"), parse_day(req.to_date, "To")
    check_range(start, end)
    params = _clean_params(req.strategy_type, req.params)
    if req.commission_per_trade * 2 >= req.initial_capital:   # one round trip would wipe out the account
        raise HTTPException(status_code=422, detail="Commission is too high for this starting capital")

    ohlcv = _fetch_ohlcv(symbol, start.isoformat(), end.isoformat())
    if len(ohlcv) < 3:
        raise HTTPException(status_code=400, detail=f"Only {len(ohlcv)} bars found for {symbol} in this date range. Try a wider date range (e.g. 6–12 months for best results).")

    df = pd.DataFrame(ohlcv)
    for col in ["close", "open", "high", "low", "volume"]:
        df[col] = df[col].astype(float)

    try:
        result = run_backtest(df=df, strategy_type=req.strategy_type, params=params,
                              initial_capital=req.initial_capital, commission=req.commission_per_trade)
    except Exception as e:
        raise server_error("Backtest", e)

    warning = None
    if not result.get("trades"):
        warning = (
            f"No trades were found in {len(ohlcv)} bars. "
            f"This strategy may need more history — try a date range of 6–24 months. "
            f"Some strategies (ICT Order Block, FVG) require specific market conditions to trigger."
        )

    return {
        "symbol": symbol,
        "strategy_type": req.strategy_type,
        "from_date": start.isoformat(),
        "to_date": end.isoformat(),
        "params": params,
        "warning": warning,
        **result,
    }
