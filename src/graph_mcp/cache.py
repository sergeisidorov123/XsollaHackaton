from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any
from urllib.parse import urlencode

import redis.asyncio as redis
from redis.exceptions import RedisError

logger = logging.getLogger("graph_mcp.cache")


class RedisCache:
    def __init__(
        self,
        url: str = "redis://localhost:6379/0",
        enabled: bool = True,
        prefix: str = "graphmcp",
        default_ttl: int = 300,
        schema_ttl: int = 3600,
    ) -> None:
        self.enabled = enabled
        self.prefix = prefix
        self.default_ttl = default_ttl
        self.schema_ttl = schema_ttl
        self._healthy = True
        self._client = None

        if self.enabled:
            self._client = redis.from_url(
                url,
                encoding="utf-8",
                decode_responses=True,
            )

    def _normalize_query(self, params: dict[str, Any] | None) -> str:
        if not params:
            return ""

        normalized: list[tuple[str, str]] = []
        for key, value in sorted(params.items()):
            if value is None:
                continue
            if isinstance(value, (list, tuple)):
                normalized.extend((key, str(item)) for item in value)
            else:
                normalized.append((key, str(value)))

        return urlencode(normalized, doseq=True)

    def _make_key(self, method: str, path: str, params: dict[str, Any] | None = None) -> str:
        query = self._normalize_query(params)
        base = f"{self.prefix}:{method}:{path}"
        return f"{base}?{query}" if query else base

    async def get(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any | None:
        if not self.enabled or not self._healthy or self._client is None:
            return None

        key = self._make_key(method, path, params)
        try:
            raw = await self._client.get(key)
            if raw is None:
                return None
            return json.loads(raw)
        except (RedisError, json.JSONDecodeError) as exc:
            logger.warning("Redis cache unavailable, falling back to API: %s", exc)
            self._healthy = False
            return None

    async def set(
        self,
        value: Any,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        ttl: int | None = None,
    ) -> None:
        if not self.enabled or not self._healthy or self._client is None:
            return

        key = self._make_key(method, path, params)
        try:
            raw = json.dumps(value, separators=(",", ":"), sort_keys=True)
            await self._client.set(key, raw, ex=ttl)
        except RedisError as exc:
            logger.warning("Redis cache unavailable, falling back to API: %s", exc)
            self._healthy = False

    async def get_cached(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None,
        fetcher: Callable[[], Any],
        ttl: int | None = None,
    ) -> Any:
        cached = await self.get(method, path, params=params)
        if cached is not None:
            return cached

        result = await fetcher()
        await self.set(result, method, path, params=params, ttl=ttl)
        return result

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
