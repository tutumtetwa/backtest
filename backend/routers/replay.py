import math
import random
import calendar
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Query, Request
import yfinance as yf
from routers.common import clean_symbol, parse_day, rate_limit, server_error

router = APIRouter()


def _simulate_intraday(daily_bar: dict, num_bars: int = 390, seed: str = "") -> list:
    """Synthetic 1-minute path that respects the day's real open, high, low and close.
    Used only when Yahoo has no real 1-minute bars for that date (it keeps about 7 days).
    Seeded per symbol+date so the same day always replays the same way."""
    random = __import__("random").Random(f"{seed}:{daily_bar['time']}")
    o = float(daily_bar["open"])
    h = float(daily_bar["high"])
    l = float(daily_bar["low"])
    c = float(daily_bar["close"])
    v = float(daily_bar["volume"])

    base_dt = datetime.strptime(daily_bar["time"], "%Y-%m-%d").replace(hour=9, minute=30)

    prices = [o]
    high_idx = random.randint(num_bars // 6, num_bars * 2 // 3)
    low_idx = random.randint(num_bars // 6, num_bars * 2 // 3)
    if high_idx == low_idx:
        low_idx = min(low_idx + 30, num_bars - 1)

    volatility = (h - l) / o / math.sqrt(num_bars)
    drift = math.log(c / o) / num_bars

    for i in range(1, num_bars):
        if i == high_idx:
            prices.append(h)
        elif i == low_idx:
            prices.append(l)
        else:
            random_return = random.gauss(drift, volatility)
            price = prices[-1] * math.exp(random_return)
            price = max(l * 0.998, min(h * 1.002, price))
            prices.append(price)

    prices[-1] = c

    bars = []
    vol_per_bar = v / num_bars
    for i in range(num_bars):
        bar_time = base_dt + timedelta(minutes=i)
        p = prices[i]
        noise = p * 0.001
        bar_o = prices[i - 1] if i > 0 else o
        bar_c = p
        bar_h = max(bar_o, bar_c) + abs(random.gauss(0, noise))
        bar_l = min(bar_o, bar_c) - abs(random.gauss(0, noise))
        bar_vol = max(0, random.gauss(vol_per_bar, vol_per_bar * 0.5))
        bars.append({
            "time": calendar.timegm(bar_time.timetuple()),
            "open": round(bar_o, 4),
            "high": round(bar_h, 4),
            "low": round(bar_l, 4),
            "close": round(bar_c, 4),
            "volume": round(bar_vol),
        })

    return bars


def _real_intraday(ticker, day: str) -> tuple:
    """Real regular-session 1-minute bars from Yahoo (available for roughly the last 7 days). ([] if none)."""
    start = datetime.strptime(day, "%Y-%m-%d")
    age = (datetime.now(timezone.utc).replace(tzinfo=None) - start).days
    for interval, max_age in (("1m", 6),):   # the chart aggregates from 1-minute bars, so only use real 1m data
        if age > max_age:
            continue
        try:
            df = ticker.history(start=day, end=(start + timedelta(days=1)).strftime("%Y-%m-%d"),
                                interval=interval, auto_adjust=True, prepost=False)
        except Exception:
            continue
        if df.empty:
            continue
        df = df.tz_convert("America/New_York").between_time("09:30", "15:59")
        bars = [{
            # chart times are shown in ET: encode the ET wall-clock time as a UTC timestamp, like the simulated bars
            "time": calendar.timegm(ts.replace(tzinfo=None).timetuple()),
            "open": round(float(r["Open"]), 4), "high": round(float(r["High"]), 4),
            "low": round(float(r["Low"]), 4), "close": round(float(r["Close"]), 4),
            "volume": int(r["Volume"]),
        } for ts, r in df.iterrows()]
        if bars:
            return bars, interval
    return [], None


@router.get("/session")
def get_replay_session(
    request: Request,
    symbol: str = Query(..., max_length=16),
    date: str = Query(...),
    days: int = Query(1, ge=1, le=10),
):
    rate_limit(request)
    symbol = clean_symbol(symbol)
    day = parse_day(date, "Date")
    ticker = yf.Ticker(symbol)

    # Fetch enough history to guarantee `days` trading days ending on/before `date`
    end_dt = datetime(day.year, day.month, day.day) + timedelta(days=1)
    start_dt = end_dt - timedelta(days=days * 2 + 10)  # buffer for weekends/holidays
    try:
        df = ticker.history(start=start_dt.strftime("%Y-%m-%d"), end=end_dt.strftime("%Y-%m-%d"),
                            interval="1d", auto_adjust=True)
    except Exception as e:
        raise server_error("Fetching market data", e)
    if df.empty:
        raise HTTPException(status_code=404, detail=f"No data found for {symbol}")

    df = df.tail(days)   # the most recent `days` trading days up to the selected date
    all_bars, sessions = [], []
    for ts, row in df.iterrows():
        date_str = ts.strftime("%Y-%m-%d")
        daily_bar = {
            "time": date_str,
            "open": round(float(row["Open"]), 4), "high": round(float(row["High"]), 4),
            "low": round(float(row["Low"]), 4), "close": round(float(row["Close"]), 4),
            "volume": int(row["Volume"]),
        }
        day_bars, interval = _real_intraday(ticker, date_str)
        source = f"real {interval}" if day_bars else "simulated"
        if not day_bars:
            day_bars = _simulate_intraday(daily_bar, seed=symbol)
        sessions.append({"date": date_str, "start_bar": len(all_bars), "daily_bar": daily_bar, "source": source})
        all_bars.extend(day_bars)

    last_session = sessions[-1]
    return {
        "symbol": symbol,
        "date": last_session["date"],
        "daily_bar": last_session["daily_bar"],
        "bars": all_bars,
        "sessions": sessions,
        # "real" when every day used Yahoo intraday bars, otherwise at least one day is a simulated path
        "data_source": "real" if all(s["source"] != "simulated" for s in sessions) else
                       ("simulated" if all(s["source"] == "simulated" for s in sessions) else "mixed"),
    }
