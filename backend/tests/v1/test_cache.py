"""
Deterministic unit tests for BoundedTTLCache using a controllable clock.
"""

from app.cache import BoundedTTLCache, make_cache_key


class _FakeClock:
    def __init__(self, start: float = 0.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_cache_hit_and_ttl_expiration():
    clock = _FakeClock()
    cache = BoundedTTLCache(max_size=4, default_ttl_seconds=10.0, clock=clock, name="test")
    key = make_cache_key("New Delhi", "2026-01-01")

    assert cache.get(key) is None
    cache.set(key, {"aqi": 120})
    assert cache.get(key) == {"aqi": 120}

    clock.advance(9.9)
    assert cache.get(key) == {"aqi": 120}

    clock.advance(0.2)
    assert cache.get(key) is None


def test_cache_evicts_least_recently_used():
    clock = _FakeClock()
    cache = BoundedTTLCache(max_size=2, default_ttl_seconds=60.0, clock=clock, name="lru")
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.get("a") == 1  # refreshes "a"
    cache.set("c", 3)  # evicts "b"
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3


def test_cache_never_stores_none_and_copies_values():
    cache = BoundedTTLCache(max_size=4, default_ttl_seconds=60.0, name="copy")
    cache.set("empty", None)
    assert len(cache) == 0

    original = {"items": [1, 2]}
    cache.set("obj", original)
    original["items"].append(3)
    cached = cache.get("obj")
    assert cached == {"items": [1, 2]}
    cached["items"].append(99)
    assert cache.get("obj") == {"items": [1, 2]}
