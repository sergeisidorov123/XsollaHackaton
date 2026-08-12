from __future__ import annotations

import asyncio
from typing import Any

import httpx

from .models import GraphApiError


class GraphApiClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        timeout: float = 30.0,
        max_attempts: int = 3,
        backoff_factor: float = 0.5,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.backoff_factor = backoff_factor
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            trust_env=False,
            headers=self._build_headers(),
        )

    def _build_headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    async def __aenter__(self) -> GraphApiClient:
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def _request(self, method: str, path: str, params: dict[str, Any] | None = None) -> Any:
        attempt = 0
        while True:
            try:
                response = await self._client.request(method, path, params=params)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                body: dict[str, Any] = {}
                try:
                    body = exc.response.json()
                except ValueError:
                    pass

                if status_code == 401:
                    raise GraphApiError(
                        status_code,
                        "Unauthorized: invalid or missing GRAPH_API_TOKEN",
                        body.get("available"),
                        body.get("filterable_fields"),
                    ) from exc
                if status_code in (400, 404):
                    raise GraphApiError(
                        status_code,
                        body.get("error") or body.get("message") or exc.response.text,
                        body.get("available"),
                        body.get("filterable_fields"),
                    ) from exc
                if status_code >= 500 and attempt < self.max_attempts - 1:
                    attempt += 1
                    await asyncio.sleep(self.backoff_factor * (2 ** (attempt - 1)))
                    continue
                raise GraphApiError(
                    status_code,
                    body.get("error") or exc.response.text,
                    body.get("available"),
                    body.get("filterable_fields"),
                ) from exc
            except httpx.TransportError as exc:
                if attempt < self.max_attempts - 1:
                    attempt += 1
                    await asyncio.sleep(self.backoff_factor * (2 ** (attempt - 1)))
                    continue
                raise GraphApiError(-1, f"Network error: {exc}") from exc

    async def fetch_list(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        model: type[Any] | None = None,
    ) -> Any:
        data = await self._request("GET", path, params=params)
        if model is not None:
            return model.model_validate(data)
        return data

    async def fetch_node(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        model: type[Any] | None = None,
    ) -> Any:
        data = await self._request("GET", path, params=params)
        if model is not None:
            return model.model_validate(data)
        return data
