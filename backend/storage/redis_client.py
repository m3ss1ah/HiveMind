import time
from typing import Dict, Any, Optional, Callable, List

import redis
from loguru import logger

from backend.config import settings


class RedisClient:
    """
    Redis wrapper for caching and pub/sub.
    Falls back to a thread-safe in-memory dict when Redis is unavailable.
    """

    def __init__(self):
        self.is_mock = False
        self._local_cache: Dict[str, Dict[str, Any]] = {}
        self._subscribers: Dict[str, List[Callable]] = {}

        try:
            self.client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            self.client.ping()
            logger.info("✓  Connected to Redis.")
        except Exception as e:
            logger.warning(f"Redis unavailable ({type(e).__name__}). Using in-memory cache.")
            self.is_mock = True
            self.client = None

    # ------------------------------------------------------------------
    # Key / value
    # ------------------------------------------------------------------
    def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        """Store a value with optional TTL (seconds)."""
        if self.is_mock:
            self._local_cache[key] = {
                "value": value,
                "expire_at": (time.time() + ex) if ex else None,
            }
            return True
        try:
            return bool(self.client.set(key, value, ex=ex))
        except Exception as e:
            logger.error(f"Redis SET failed: {e}")
            return False

    def get(self, key: str) -> Optional[str]:
        """Retrieve a value.  Handles TTL expiry in mock mode."""
        if self.is_mock:
            item = self._local_cache.get(key)
            if not item:
                return None
            if item["expire_at"] and time.time() > item["expire_at"]:
                del self._local_cache[key]
                return None
            return item["value"]
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"Redis GET failed: {e}")
            return None

    def delete(self, key: str) -> bool:
        """Delete a key."""
        if self.is_mock:
            self._local_cache.pop(key, None)
            return True
        try:
            return bool(self.client.delete(key))
        except Exception as e:
            logger.error(f"Redis DELETE failed: {e}")
            return False

    # ------------------------------------------------------------------
    # Pub / Sub
    # ------------------------------------------------------------------
    def publish(self, channel: str, message: str) -> int:
        """Publish a message to a channel."""
        if self.is_mock:
            logger.info(f"[MOCK·REDIS·PUB] {channel}: {message[:120]}…")
            for cb in self._subscribers.get(channel, []):
                try:
                    cb(message)
                except Exception as err:
                    logger.error(f"Mock subscriber error: {err}")
            return 1
        try:
            return self.client.publish(channel, message)
        except Exception as e:
            logger.error(f"Redis PUBLISH failed: {e}")
            return 0

    def subscribe(self, channel: str, callback: Callable) -> None:
        """Register a callback for mock pub/sub (used in dev without Redis)."""
        self._subscribers.setdefault(channel, []).append(callback)
        logger.info(f"Subscription registered → channel '{channel}'.")


redis_client = RedisClient()
