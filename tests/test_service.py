import pytest
import respx
from httpx import Response

from graph_mcp.service import aggregate_metrics, get_graph_schema, get_graph_stats, health


@respx.mock
@pytest.mark.asyncio
async def test_get_graph_schema_caches_response() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/schema").mock(
        return_value=Response(200, json={"nodes": [], "relationships": []})
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await get_graph_schema()

    assert result["nodes"] == []


@respx.mock
@pytest.mark.asyncio
async def test_get_graph_stats_caches_response() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/stats").mock(
        return_value=Response(200, json={"nodes": [], "relationships": []})
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await get_graph_stats()

    assert result["nodes"] == []


@respx.mock
@pytest.mark.asyncio
async def test_aggregate_metrics_returns_metric_aggregate() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/metrics/daily").mock(
        return_value=Response(
            200,
            json={
                "measure": "revenue_usd",
                "group_by": "day",
                "total": 123.45,
                "rows": [{"key": "2026-01-01", "value": 123.45}],
            },
        )
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await aggregate_metrics()

    assert result.measure == "revenue_usd"
    assert result.total == 123.45


@respx.mock
@pytest.mark.asyncio
async def test_health_returns_status() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/health").mock(return_value=Response(200, json={"status": "ok"}))

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await health()

    assert result["status"] == "ok"


@respx.mock
@pytest.mark.asyncio
async def test_list_nodes_for_core_type() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/nodes/employees").mock(
        return_value=Response(
            200,
            json={
                "count": 1,
                "limit": 50,
                "offset": 0,
                "items": [{"id": "emp-1", "name": "Alice"}],
            },
        )
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await __import__("graph_mcp.service", fromlist=["list_nodes"]).list_nodes(
            "employees",
            limit=50,
            cursor=None,
            sort="name",
            q="Alice",
            filters={"location": "London"},
        )

    assert result["count"] == 1
    assert result["items"][0]["id"] == "emp-1"


@respx.mock
@pytest.mark.asyncio
async def test_get_node_for_core_type() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/nodes/employees/emp-1").mock(
        return_value=Response(200, json={"id": "emp-1", "name": "Alice"})
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await __import__("graph_mcp.service", fromlist=["get_node"]).get_node(
            "employees",
            "emp-1",
        )

    assert result["id"] == "emp-1"


@respx.mock
@pytest.mark.asyncio
async def test_list_relationships_for_core_type() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/relationships/reports-to").mock(
        return_value=Response(
            200,
            json={
                "count": 1,
                "limit": 50,
                "offset": 0,
                "items": [{"from": "emp-1", "to": "emp-2"}],
            },
        )
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await __import__("graph_mcp.service", fromlist=["list_relationships"]).list_relationships(
            "reports-to",
            limit=50,
            from_id="emp-1",
            to_id="emp-2",
        )

    assert result["count"] == 1
    assert result["items"][0]["from"] == "emp-1"
