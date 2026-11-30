"""API input validation (no network: every case is rejected before market data is fetched)."""
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)
GOOD = {"symbol": "AAPL", "from_date": "2022-01-01", "to_date": "2024-01-01",
        "strategy_type": "sma_crossover", "params": {"fast_period": 10, "slow_period": 30}}


def run(**changes):
    return client.post("/backtest/run", json={**GOOD, **changes})


def test_rejects_bad_symbols():
    assert run(symbol="AAPL; DROP").status_code == 422
    assert run(symbol="").status_code == 422


def test_rejects_bad_dates():
    assert run(from_date="2024-01-01", to_date="2022-01-01").status_code == 422
    assert run(from_date="yesterday").status_code == 422
    assert run(from_date="1900-01-01").status_code == 422


def test_rejects_out_of_range_params_and_unknown_strategies():
    assert run(params={"fast_period": 10_000}).status_code == 422
    assert run(strategy_type="nope").status_code == 422


def test_strategies_list():
    r = client.get("/backtest/strategies")
    assert r.status_code == 200 and len(r.json()["strategies"]) == 9


def test_login_rejects_wrong_password():
    assert client.post("/auth/login", json={"email": "demo@alphatest.com", "password": "wrongpass"}).status_code == 401


def test_login_is_rate_limited_per_client():
    from routers import common
    common._hits.clear()
    codes = [client.post("/auth/login", json={"email": "x@y.com", "password": "wrongpass"},
                         headers={"x-real-ip": "203.0.113.9"}).status_code for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[10] == 429
    # a spoofed X-Forwarded-For does not reset the limit
    assert client.post("/auth/login", json={"email": "x@y.com", "password": "wrongpass"},
                       headers={"x-real-ip": "203.0.113.9", "x-forwarded-for": "1.2.3.4"}).status_code == 429
    common._hits.clear()
