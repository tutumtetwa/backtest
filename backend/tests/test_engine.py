"""Engine tests on synthetic prices, so every expected number can be checked by hand."""
import numpy as np
import pandas as pd
import pytest

from engine.backtest import _buy_and_hold, _compute_metrics, _simulate_trades, run_backtest


def prices(closes):
    days = pd.bdate_range("2024-01-01", periods=len(closes))
    return pd.DataFrame({"time": [d.strftime("%Y-%m-%d") for d in days], "open": closes, "high": closes,
                         "low": closes, "close": [float(c) for c in closes], "volume": [1000.0] * len(closes)})


def test_single_trade_pnl_counts_both_commissions():
    df = prices([100, 100, 110, 110])
    signal = pd.Series([0, 1, 1, 0])          # buy at 100 (bar 1), sell at 110 (bar 3)
    trades, curve, bars_in = _simulate_trades(df, signal, initial_capital=1000, commission=1)
    shares = 999 / 100
    assert len(trades) == 1
    assert trades[0]["pnl"] == pytest.approx(shares * 10 - 2, abs=0.01)
    assert curve[-1]["value"] == pytest.approx(1000 + shares * 10 - 2, abs=0.01)
    assert bars_in == 2


def test_exposure_is_share_of_bars_in_a_position():
    df = prices([10] * 10)
    signal = pd.Series([0, 1, 1, 1, 1, 0, 0, 0, 0, 0])
    trades, curve, bars_in = _simulate_trades(df, signal, 1000, 0)
    metrics, _ = _compute_metrics(trades, curve, 1000, bars_in)
    assert metrics["exposure_pct"] == 40.0


def test_open_position_is_closed_on_the_last_bar():
    df = prices([100, 100, 120])
    trades, curve, _ = _simulate_trades(df, pd.Series([0, 1, 1]), 1000, 0)
    assert trades[-1]["exit_date"] == df["time"].iloc[-1]
    assert curve[-1]["value"] == pytest.approx(1200)


def test_drawdown_and_its_duration():
    curve = [{"time": str(i), "value": v} for i, v in enumerate([100, 120, 90, 100, 130])]
    metrics, dd = _compute_metrics([], curve, 100, 0)
    assert metrics["max_drawdown_pct"] == pytest.approx(-25.0)   # 120 -> 90
    assert metrics["max_drawdown_duration_days"] == 2              # below the 120 high for 2 bars
    assert dd[2]["value"] == pytest.approx(-25.0)


def test_profit_factor_is_undefined_without_losses():
    curve = [{"time": str(i), "value": 1000 + i} for i in range(5)]
    trades = [{"pnl": 5.0, "return_pct": 0.5}]
    metrics, _ = _compute_metrics(trades, curve, 1000, 0)
    assert metrics["profit_factor"] is None
    assert metrics["win_rate"] == 100.0


def test_sharpe_is_zero_for_a_flat_curve_and_positive_for_steady_gains():
    flat = [{"time": str(i), "value": 1000.0} for i in range(50)]
    assert _compute_metrics([], flat, 1000, 0)[0]["sharpe_ratio"] == 0.0
    rng = np.random.default_rng(0)
    values = 1000 * np.cumprod(1 + rng.normal(0.002, 0.005, 300))   # ~50%/yr drift, low noise
    up = [{"time": str(i), "value": float(v)} for i, v in enumerate(values)]
    assert _compute_metrics([], up, 1000, 0)[0]["sharpe_ratio"] > 2


def test_buy_and_hold_benchmark():
    bench = _buy_and_hold(prices([50, 55, 60]), initial_capital=1000, commission=0)
    assert bench["total_return_pct"] == pytest.approx(20.0)
    assert bench["equity_curve"][0]["value"] == pytest.approx(1000)


def test_sma_crossover_only_uses_past_data():
    """Changing a future price must not change any earlier signal (no look-ahead)."""
    base = list(np.linspace(100, 150, 60)) + list(np.linspace(150, 100, 60))
    a = run_backtest(prices(base), "sma_crossover", {"fast_period": 5, "slow_period": 20}, 10000, 0)
    changed = base[:-1] + [999.0]
    b = run_backtest(prices(changed), "sma_crossover", {"fast_period": 5, "slow_period": 20}, 10000, 0)
    assert a["equity_curve"][:-1] == b["equity_curve"][:-1]


def test_unknown_strategy_is_rejected():
    with pytest.raises(ValueError):
        run_backtest(prices([1, 2, 3]), "nope", {}, 1000, 0)
