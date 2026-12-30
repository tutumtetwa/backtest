"""Shared input validation, error handling and a light rate limit for the public API."""
import logging
import re
import time
from collections import defaultdict, deque
from datetime import date

from fastapi import HTTPException, Request

log = logging.getLogger("alphatest")

SYMBOL_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-=^]{0,14}$")
MAX_YEARS = 25
MAX_CACHED_WINDOWS = 32   # a 25-year window takes megabytes, so cap how many each cache keeps


def clean_symbol(symbol: str) -> str:
    s = (symbol or "").strip().upper()
    if not SYMBOL_RE.match(s):
        raise HTTPException(status_code=422, detail="Enter a valid ticker symbol, like AAPL or ES=F")
    return s


def parse_day(value: str, field: str) -> date:
    try:
        day = date.fromisoformat(value)
        if not 1900 <= day.year <= 2100:   # date arithmetic overflows at the ends of the calendar
            raise ValueError(value)
        return day
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail=f"{field} must be a date like 2024-01-31")


def check_range(start: date, end: date) -> None:
    if start >= end:
        raise HTTPException(status_code=422, detail="The start date must be before the end date")
    if (end - start).days > MAX_YEARS * 366:
        raise HTTPException(status_code=422, detail=f"Pick a range of {MAX_YEARS} years or less")


_hits: dict = defaultdict(deque)


def client_ip(request: Request) -> str:
    """Prefer headers the platform sets itself (Vercel overwrites these), not the client-supplied X-Forwarded-For chain."""
    for h in ("x-vercel-forwarded-for", "x-real-ip"):
        v = request.headers.get(h)
        if v:
            return v.split(",")[0].strip()
    return request.client.host if request.client else "?"


def rate_limit(request: Request, limit: int = 30, window: float = 60.0, bucket: str = "api") -> None:
    """Per-IP sliding window. Approximate on serverless (per instance), but stops casual abuse."""
    ip = client_ip(request)
    now = time.monotonic()
    q = _hits[(bucket, ip)]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(status_code=429, detail="Too many requests. Wait a minute and try again.")
    q.append(now)
    if len(_hits) > 10_000:
        _hits.clear()


def server_error(context: str, exc: Exception) -> HTTPException:
    log.exception("%s failed: %s", context, exc)
    return HTTPException(status_code=500, detail=f"{context} failed. Please try again.")
