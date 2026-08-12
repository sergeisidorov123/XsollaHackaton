from __future__ import annotations

from typing import Any, Literal

from .cache import RedisCache
from .client import GraphApiClient
from .config import get_settings
from .constants import ALL_NODE_TYPES, ALL_REL_TYPES, CORE_NODE_TYPES, CORE_REL_TYPES
from .models import MetricAggregate
from .mock import MockProvider

_cache: RedisCache | None = None


def _get_cache() -> RedisCache:
    global _cache
    if _cache is None:
        settings = get_settings()
        _cache = RedisCache(
            url=settings.redis_url,
            enabled=settings.cache_enabled,
            prefix=settings.cache_prefix,
            default_ttl=settings.cache_ttl_default,
            schema_ttl=settings.cache_ttl_schema,
        )
    return _cache


def _get_client() -> GraphApiClient:
    settings = get_settings()
    return GraphApiClient(
        settings.graph_api_base_url,
        settings.graph_api_token,
        timeout=settings.http_timeout,
    )


def _use_mock(path: str) -> bool:
    mode = get_settings().mock_mode
    if mode == "all":
        return True
    if mode != "non_core":
        return False

    if path.startswith("/v1/nodes/"):
        parts = path.strip("/").split("/")
        if len(parts) >= 3:
            return parts[2] not in CORE_NODE_TYPES
        return False
    if path.startswith("/v1/relationships/"):
        parts = path.strip("/").split("/")
        if len(parts) >= 3:
            return parts[2] not in CORE_REL_TYPES
        return False
    return False


def _get_provider(path: str) -> GraphApiClient | MockProvider:
    if _use_mock(path):
        return MockProvider()
    return _get_client()


def _compact_params(params: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in params.items() if value is not None}


def _validate_node_type(node_type: str) -> str:
    if node_type not in ALL_NODE_TYPES:
        raise ValueError(f"Unsupported node type: {node_type}")
    return node_type


def _validate_rel_type(rel_type: str) -> str:
    if rel_type not in ALL_REL_TYPES:
        raise ValueError(f"Unsupported relationship type: {rel_type}")
    return rel_type


async def list_nodes(
    node_type: str,
    limit: int = 50,
    offset: int | None = None,
    cursor: str | None = None,
    sort: str | None = None,
    q: str | None = None,
    filters: dict[str, str] | None = None,
) -> Any:
    node_type = _validate_node_type(node_type)
    params: dict[str, Any] = {
        "limit": limit,
        "offset": offset,
        "cursor": cursor,
        "sort": sort,
        "q": q,
    }
    if filters:
        params.update(filters)

    path = f"/v1/nodes/{node_type}"
    provider = _get_provider(path)
    if isinstance(provider, MockProvider):
        async with provider:
            return await provider.fetch_list(path, params=_compact_params(params))

    async with provider as client:
        return await client.fetch_list(path, params=_compact_params(params))


async def get_node(node_type: str, node_id: str) -> Any:
    node_type = _validate_node_type(node_type)
    path = f"/v1/nodes/{node_type}/{node_id}"
    provider = _get_provider(path)
    if isinstance(provider, MockProvider):
        async with provider:
            return await provider.fetch_node(path)

    async with provider as client:
        return await client.fetch_node(path)


async def list_relationships(
    rel_type: str,
    limit: int = 50,
    offset: int | None = None,
    cursor: str | None = None,
    sort: str | None = None,
    from_id: str | None = None,
    to_id: str | None = None,
    filters: dict[str, str] | None = None,
) -> Any:
    rel_type = _validate_rel_type(rel_type)
    params: dict[str, Any] = {
        "limit": limit,
        "offset": offset,
        "cursor": cursor,
        "sort": sort,
        "from": from_id,
        "to": to_id,
    }
    if filters:
        params.update(filters)
    path = f"/v1/relationships/{rel_type}"
    provider = _get_provider(path)
    if isinstance(provider, MockProvider):
        async with provider:
            return await provider.fetch_list(path, params=_compact_params(params))

    async with provider as client:
        return await client.fetch_list(path, params=_compact_params(params))


async def _fetch_employees_by_ids(ids: list[str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for employee_id in ids:
        result[employee_id] = await get_node("employees", employee_id)
    return result


async def get_org_chart(
    employee_id: str,
    depth: int = 1,
    direction: Literal["down", "up"] = "down",
) -> Any:
    root = await get_node("employees", employee_id)
    if depth <= 0:
        return {"employee": root, "direction": direction, "depth": depth, "items": []}

    async def _walk(current_id: str, current_depth: int) -> list[dict[str, Any]]:
        if current_depth >= depth:
            return []

        if direction == "down":
            relationships = await list_relationships("reports-to", to_id=current_id, limit=50)
            related_key = "from"
        else:
            relationships = await list_relationships("reports-to", from_id=current_id, limit=50)
            related_key = "to"

        items: list[dict[str, Any]] = []
        for relationship in relationships.get("items", []):
            related_employee_id = relationship.get(related_key)
            if not related_employee_id:
                continue
            employee = await get_node("employees", related_employee_id)
            subtree = await _walk(related_employee_id, current_depth + 1)
            items.append({"relationship": relationship, "employee": employee, "items": subtree})
        return items

    items = await _walk(employee_id, 0)
    return {"employee": root, "direction": direction, "depth": depth, "items": items}


async def get_employee_skills(employee_id: str) -> Any:
    relationships = await list_relationships("has-skill", from_id=employee_id, limit=50)
    skill_ids = [relationship.get("to") for relationship in relationships.get("items", []) if relationship.get("to")]
    skills: list[dict[str, Any]] = []
    for relationship in relationships.get("items", []):
        skill_id = relationship.get("to")
        if not skill_id:
            continue
        skill = await get_node("skills", skill_id)
        skills.append(
            {
                "skill": skill,
                "level": relationship.get("props", {}).get("level"),
                "relationship": relationship,
            }
        )
    return {"employee_id": employee_id, "skills": skills}


async def get_product_performance(
    product_id: str,
    measure: str = "revenue_usd",
    date_from: str | None = None,
    date_to: str | None = None,
) -> Any:
    product = await get_node("products", product_id)
    metrics = await aggregate_metrics(
        measure=measure,
        group_by="day",
        product_id=product_id,
        from_date=date_from,
        to_date=date_to,
    )
    return {"product": product, "performance": metrics.model_dump()}


async def get_graph_schema() -> Any:
    cache = _get_cache()
    path = "/v1/schema"
    provider = _get_provider(path)
    if isinstance(provider, MockProvider):
        async with provider:
            return await provider.fetch_list(path)

    async with _get_client() as client:
        return await cache.get_cached(
            "GET",
            path,
            None,
            lambda: client.fetch_list(path),
            ttl=get_settings().cache_ttl_schema,
        )


async def get_graph_stats() -> Any:
    cache = _get_cache()
    path = "/v1/stats"
    provider = _get_provider(path)
    if isinstance(provider, MockProvider):
        async with provider:
            return await provider.fetch_list(path)

    async with _get_client() as client:
        return await cache.get_cached(
            "GET",
            path,
            None,
            lambda: client.fetch_list(path),
            ttl=get_settings().cache_ttl_schema,
        )


async def aggregate_metrics(
    measure: str = "revenue_usd",
    group_by: str = "day",
    product_id: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
) -> MetricAggregate:
    params: dict[str, Any] = {
        "measure": measure,
        "group_by": group_by,
    }
    if product_id is not None:
        params["product_id"] = product_id
    if from_date is not None:
        params["from"] = from_date
    if to_date is not None:
        params["to"] = to_date

    path = "/v1/metrics/daily"
    provider = _get_provider(path)
    if isinstance(provider, MockProvider):
        async with provider:
            data = await provider.fetch_list(path, params=params)
    else:
        async with _get_client() as client:
            data = await client.fetch_list(path, params=params)
    return MetricAggregate.model_validate(data)


async def health() -> Any:
    path = "/health"
    provider = _get_provider(path)
    if isinstance(provider, MockProvider):
        async with provider:
            return await provider.fetch_node(path)

    async with _get_client() as client:
        return await client.fetch_node(path)
