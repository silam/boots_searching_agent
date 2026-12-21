

import json
import hashlib
import threading
import time
from abc import ABC, abstractmethod
from typing import Any

# Generate a cache key based on the payload dictionary.
def make_key(payload: dict[str, Any]) -> str:

    # Convert the payload dictionary to a JSON-encoded byte string.
    
    blob = json.dumps(payload, sort_keys=True, default=str).encode()

    # Create a SHA-256 hash of the JSON-encoded payload to use as the cache key.
    # Return the first 32 characters of the hash as the cache key.
    return "search:" + hashlib.sha256(blob).hexdigest()[:32]

# Abstract cache interface defining the required methods for any cache backend.
class Cache(ABC):
    backend: str

    @abstractmethod
    def get(self, key: str) -> dict | None:
        raise NotImplementedError

    @abstractmethod
    def set(self, key: str, value: dict, ttl_s: int) -> None:
        raise NotImplementedError


# In-memory cache backend implementation.
class MemoryCache(Cache):
    backend = "memory"
    # In-memory cache implementation with a maximum number of items and TTL support.
    def __init__(self, max_items: int = 1000):
        self._data: dict[str, tuple[float, dict]] = {}
        self._lock = threading.Lock()
        self.max_items = max_items

    # Retrieve an item from the cache if it exists and hasn't expired.
    def get(self, key: str) -> dict | None:
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return None
            expires, value = item
            if expires < time.time():
                del self._data[key]
                return None
            return value

    # Store an item in the cache with a time-to-live (TTL).
    def set(self, key: str, value: dict, ttl_s: int) -> None:
        with self._lock:
            if len(self._data) >= self.max_items and key not in self._data:
                # Remove the item with the earliest expiration time.
                # Find and remove the item with the earliest expiration time to make space.
                # For each key k, look up its value in self._data, take the first element, and use that element for comparison.
                self._data.pop(min(self._data, key=lambda k: self._data[k][0]))
            self._data[key] = (time.time() + ttl_s, value)

# ---------------------------------------------------
class RedisCache(Cache):
    backend = "redis"

    def __init__(self, url: str):
        import redis
        
        self.client = redis.Redis.from_url(url, socket_timeout=0.5,
                        socket_connection_timeout=0.5 )
        self.client.ping()

    def get(self, key: str) -> dict | None:
        try:
            raw = self.client.get(key)
            return json.loads(raw) if raw else None
        except Exception as e:
            print(f"Redis fail {e}")
            return None
    
    def set(self, key: str, value: dict , ttl_s: int) -> None:
        try:
            self.client.setex(key, ttl_s, json.dumps(value, default=str))
        except Exception as e:
            print(f"Redis set fail {e}")



#-----------------------------------------------------------
def build_cache(redis_url: str | None) -> Cache:
    if redis_url:
        try:
            return RedisCache(redis_url)
        except Exception:
            print("Redis is unavailable, falling back to memory cache")
    return MemoryCache()

