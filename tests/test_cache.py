import json
from unittest.mock import AsyncMock

import pytest
import redis

from graph_mcp.cache import RedisCache


@pytest.mark.asyncio
async def test_cache_get_returns_cached_value() -> None:
    cache = RedisCache(url="redis://localhost:6379/0", enabled=True)
    cache._client = AsyncMock()
    cache._healthy = True
    cache._client.get.return_value = json.dumps({"count": 1, "limit": 50, "offset": 0, "items": []})

    result = await cache.get("GET", "/v1/nodes/employees")

    assert result == {"count": 1, "limit": 50, "offset": 0, "items": []}
    cache._client.get.assert_awaited_once()


@pytest.mark.asyncio
async def test_cache_set_stores_json_and_ttl() -> None:
    cache = RedisCache(url="redis://localhost:6379/0", enabled=True)
    cache._client = AsyncMock()
    cache._healthy = True

    await cache.set(
        {"key": "value"},
        "GET",
        "/v1/schema",
        ttl=123,
    )

    cache._client.set.assert_awaited_once_with(
        "graphmcp:GET:/v1/schema",
        json.dumps({"key": "value"}, separators=(",", ":"), sort_keys=True),
        ex=123,
    )


@pytest.mark.asyncio
async def test_cache_becomes_unhealthy_on_redis_error() -> None:
    cache = RedisCache(url="redis://localhost:6379/0", enabled=True)
    cache._client = AsyncMock()
    cache._healthy = True
    cache._client.get.side_effect = redis.RedisError("connection lost")

    result = await cache.get("GET", "/v1/nodes/employees")

    assert result is None
    assert cache._healthy is False
