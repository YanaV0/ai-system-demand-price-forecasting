import pytest
from fastapi import HTTPException

from src.limiter import MemoryRateLimiter


def make(limit=1, window=60):
    now = [0.0]
    return MemoryRateLimiter(limit, window, clock=lambda: now[0]), now

def test_expired_window():
    limiter, now = make()
    limiter.check("A")
    now[0] = 60.0
    limiter.check("A")  # первая запись уже вышла из окна

def test_rejects_when_window_is_full():
    limiter, now = make()
    limiter.check("A")
    now[0] = 10.0
    with pytest.raises(HTTPException) as exc:
        limiter.check("A")
    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"] == "50"

def test_clients_are_independent():
    limiter, _ = make()
    limiter.check("A")
    limiter.check("B")

def test_rejected_attempt_is_not_recorded():
    limiter, now = make()
    limiter.check("A")
    now[0] = 30.0
    with pytest.raises(HTTPException):
        limiter.check("A")
    now[0] = 60.0
    limiter.check("A")  # отказ в t=30 окно не продлил

def test_invalid_params():
    with pytest.raises(ValueError):
        MemoryRateLimiter(limit=0)
    with pytest.raises(ValueError):
        MemoryRateLimiter(window_seconds=0)