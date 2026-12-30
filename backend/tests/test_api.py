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


def test_rejects_numbers_the_engine_cannot_handle():
    assert run(params={"fast_period": 10 ** 400}).status_code == 422
    assert run(initial_capital=0.001).status_code == 422
    assert run(initial_capital=100, commission_per_trade=200).status_code == 422


def test_rejects_dates_at_the_ends_of_the_calendar():
    for day in ("0001-01-01", "9999-12-31"):
        assert client.get("/replay/session", params={"symbol": "AAPL", "date": day}).status_code == 422


def test_market_data_caches_stay_small(monkeypatch):
    """Long date ranges take megabytes each, so the caches must not hold hundreds of them."""
    from routers import backtest, common, data
    monkeypatch.setattr(data, "_fetch_yf", lambda *a: [])
    monkeypatch.setattr(data, "_cache", {})
    for i in range(common.MAX_CACHED_WINDOWS + 5):
        common._hits.clear()
        params = {"symbol": f"T{i}", "from": "2022-01-01", "to": "2024-01-01"}
        assert client.get("/data/ohlcv", params=params).status_code == 200
    common._hits.clear()
    assert len(data._cache) == common.MAX_CACHED_WINDOWS <= 64
    assert backtest._fetch_ohlcv_cached.cache_info().maxsize == common.MAX_CACHED_WINDOWS


def me(token):
    return client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code


def test_only_our_own_unexpired_hs256_tokens_are_accepted():
    import time

    import jwt

    from routers.auth import JWT_SECRET
    claims = {"sub": "uid-demo", "email": "demo@alphatest.com", "exp": int(time.time()) + 60}
    assert me(jwt.encode(claims, JWT_SECRET, algorithm="HS256")) == 200
    assert me(jwt.encode(claims, None, algorithm="none")) == 401
    assert me(jwt.encode(claims, JWT_SECRET, algorithm="HS512")) == 401
    assert me(jwt.encode(claims, "x" * 64, algorithm="HS256")) == 401
    assert me(jwt.encode({**claims, "exp": 1}, JWT_SECRET, algorithm="HS256")) == 401
    assert me(jwt.encode({"sub": "uid-demo", "email": "x"}, JWT_SECRET, algorithm="HS256")) == 401   # never expires


def test_login_token_works():
    from routers import common
    common._hits.clear()
    r = client.post("/auth/login", json={"email": "demo@alphatest.com", "password": "demo1234"})
    assert r.status_code == 200 and me(r.json()["access_token"]) == 200
