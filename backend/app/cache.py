"""
Lightweight bounded in-memory TTL cache using the Python standard library.

NOTE: In-memory cache is local to each Lambda execution environment (container).
It is not shared across containers and does not survive cold starts or restarts.
"""

import copy
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Optional

from .logging_config import log_event


class BoundedTTLCache:
    """Thread-safe bounded LRU/TTL cache with optional controllable clock."""

    def __init__(
        self,
        max_size: int = 128,
        default_ttl_seconds: float = 300.0,
        clock: Callable[[], float] = time.monotonic,
        name: str = "default",
    ):
        self._max_size = max(1, max_size)
        self._default_ttl = float(default_ttl_seconds)
        self._clock = clock
        self._name = name
        self._lock = threading.Lock()
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()

    def get(self, key: str) -> Optional[Any]:
        now = self._clock()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                log_event("cache_miss", message=f"cache miss ({self._name})", provider=self._name)
                return None
            expires_at, value = entry
            if now >= expires_at:
                del self._store[key]
                log_event("cache_expired", message=f"cache expired ({self._name})", provider=self._name)
                return None
            self._store.move_to_end(key)
            log_event("cache_hit", message=f"cache hit ({self._name})", provider=self._name)
            return copy.deepcopy(value)

    def set(self, key: str, value: Any, ttl_seconds: Optional[float] = None) -> None:
        if value is None:
            return
        ttl = self._default_ttl if ttl_seconds is None else float(ttl_seconds)
        if ttl <= 0:
            return
        expires_at = self._clock() + ttl
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = (expires_at, copy.deepcopy(value))
            while len(self._store) > self._max_size:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)


def make_cache_key(*parts: Any) -> str:
    """Build a normalized cache key from stringifiable parts."""
    return "|".join(str(p).strip().lower() for p in parts)


# Pre-configured engineering-default caches (local to each process/container)
geocoding_cache = BoundedTTLCache(max_size=256, default_ttl_seconds=86400.0, name="geocoding")
air_quality_cache = BoundedTTLCache(max_size=128, default_ttl_seconds=300.0, name="air_quality")
weather_cache = BoundedTTLCache(max_size=128, default_ttl_seconds=300.0, name="weather")
