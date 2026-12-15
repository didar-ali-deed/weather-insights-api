"""In-memory TTL caching layer powered by cachetools."""

import asyncio
from typing import Any

from cachetools import TTLCache


class CityTTLCache:
    """Async-safe TTL cache keyed by normalized city names and namespaces."""

    def __init__(self, maxsize: int = 256, ttl: int = 600) -> None:
        self._cache: TTLCache[str, Any] = TTLCache(maxsize=maxsize, ttl=ttl)
        self._lock = asyncio.Lock()

    @staticmethod
    def build_key(namespace: str, city: str, *extra: Any) -> str:
        """Build a normalized cache key for a city and optional parameters."""
        normalized_city = " ".join(city.strip().lower().split())
        parts = [namespace, normalized_city, *(str(item) for item in extra)]
        return ":".join(parts)

    async def get(self, key: str) -> Any | None:
        """Retrieve a cached value if present and not expired."""
        async with self._lock:
            return self._cache.get(key)

    async def set(self, key: str, value: Any) -> None:
        """Store a value in the TTL cache."""
        async with self._lock:
            self._cache[key] = value

    async def clear(self) -> None:
        """Evict all entries from the cache."""
        async with self._lock:
            self._cache.clear()

    def __len__(self) -> int:
        return len(self._cache)
