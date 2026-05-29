"""
Shared Redis cache utilities for all microservices.
Can be copied into each service's directory.
"""

import os
import json
import redis.asyncio as redis
from typing import Optional

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))


def get_redis_client() -> redis.Redis:
    """Create a Redis client with connection pooling."""
    return redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )


async def get_cache(key: str) -> Optional[dict]:
    """Get a cached value by key. Returns None if not found or Redis is down."""
    try:
        r = get_redis_client()
        cached = await r.get(key)
        await r.close()
        if cached:
            return json.loads(cached)
    except Exception:
        pass  # Non-fatal: treat as cache miss
    return None


async def set_cache(key: str, value: dict, ttl: int = 300):
    """Set a cached value with TTL in seconds."""
    try:
        r = get_redis_client()
        await r.setex(key, ttl, json.dumps(value))
        await r.close()
    except Exception:
        pass  # Non-fatal: logging continues without cache


async def delete_cache(key: str):
    """Delete a cached value by key."""
    try:
        r = get_redis_client()
        await r.delete(key)
        await r.close()
    except Exception:
        pass
