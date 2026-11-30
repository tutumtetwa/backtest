# AlphaTest: Strategy Backtesting Platform

**Live:** https://alphatest-olive.vercel.app (click **Launch live demo**; no sign-up)

Backtest trading strategies on years of real daily price history, measure them like a quant would, and see whether they
actually beat buying and holding. Then replay a market session bar by bar and paper-trade it.

![AlphaTest landing page](docs/landing.png)

## Features
- **9 strategies with validated parameters:** SMA/EMA crossovers, RSI mean reversion, MACD, Bollinger Bands,
  N-day breakout (Turtle), triple-EMA pullback, and ICT order blocks / fair value gaps
- **Real metrics:** total return, CAGR, Sharpe and Sortino ratios, max drawdown and its duration, win rate,
  profit factor, time in market and a full trade log
- **Buy-and-hold benchmark:** every run is compared with holding the same stock over the same window
- **Market replay:** step through a regular session candle by candle and paper-trade it. Recent sessions use
  **real 1-minute bars**; older days (Yahoo keeps about 7 days of minute data) are **clearly labeled simulations**
  built from that day's real open, high, low and close
- **Works on mobile**, and the demo opens straight into a sample backtest

![Backtest results with buy-and-hold benchmark](docs/backtest.png)

## Architecture
```
frontend/  React 18 + TypeScript + Vite + Tailwind + Zustand + Recharts   → Vercel (static, code-split per page)
backend/   FastAPI + pandas/NumPy backtest engine                       → Vercel Python function
data       Yahoo Finance (split- and dividend-adjusted daily bars, cached per request window)
```

**How a backtest runs:** the API validates the ticker, dates and parameters → fetches daily bars → the strategy
produces a long/flat signal per bar → the simulator fills at that bar's close (no look-ahead), charging commission on
entry and exit → metrics and the buy-and-hold benchmark are computed from the equity curve.

### Metric definitions
| Metric | Definition |
|---|---|
| Sharpe | Annualized mean daily excess return over a 5% risk-free rate ÷ std of daily returns |
| Sortino | Same numerator ÷ downside deviation of excess returns over all days |
| Max drawdown | Largest % fall from a running equity high; duration = longest stretch below a high (bars) |
| Profit factor | Gross profit ÷ gross loss of closed trades (∞ when there are no losing trades) |
| Time in market | Share of bars with an open position |

## Engineering notes
- **Tested engine:** `backend/tests` checks P&L and commissions, exposure, drawdown and duration, Sharpe,
  the benchmark, and that **changing a future price never changes an earlier trade** (no look-ahead). CI runs them on every push.
- **Validated, rate-limited API:** tickers, date ranges (≤ 25 years) and strategy parameters (to their declared ranges)
  are checked server-side; requests are rate-limited per IP; internal errors are logged, never returned.
- **Auth:** signed, expiring JWTs (HS256) with PBKDF2-hashed passwords. It's a portfolio demo, so accounts live in memory.

![Market replay with real 1-minute data](docs/replay.png)

## Run locally
```bash
# API
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn main:app --reload                                      # :8000
.venv/bin/pip install pytest httpx && .venv/bin/python -m pytest -q      # tests

# Web
cd frontend && npm install && VITE_API_URL=http://localhost:8000 npm run dev   # :5173
```
Set `JWT_SECRET` in production. Without it, a random secret is generated at startup.

*For research and education only, not investment advice.*

## License
MIT
