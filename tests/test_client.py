
import pytest
import respx
from httpx import Response

from graph_mcp.client import GraphApiClient
from graph_mcp.models import GraphApiError


@respx.mock
@pytest.mark.asyncio
async def test_fetch_list_adds_authorization_header() -> None:
    api_url = "https://example.com"
    route = respx.get(f"{api_url}/v1/nodes/employees").mock(
        return_value=Response(
            200,
            json={"count": 0, "limit": 50, "offset": 0, "items": []},
        )
    )

    async with GraphApiClient(api_url, "secret-token") as client:
        await client.fetch_list("/v1/nodes/employees")

    assert route.called
    assert route.calls[0].request.headers["Authorization"] == "Bearer secret-token"


@respx.mock
@pytest.mark.asyncio
async def test_fetch_list_retries_on_server_error() -> None:
    api_url = "https://example.com"
    responses = [
        Response(500, json={"error": "server error"}),
        Response(500, json={"error": "server error"}),
        Response(200, json={"count": 0, "limit": 50, "offset": 0, "items": []}),
    ]
    route = respx.get(f"{api_url}/v1/nodes/employees").mock(side_effect=responses)

    async with GraphApiClient(api_url, "secret-token", max_attempts=3, backoff_factor=0) as client:
        data = await client.fetch_list("/v1/nodes/employees")

    assert route.call_count == 3
    assert data["count"] == 0


@respx.mock
@pytest.mark.asyncio
async def test_http_400_raises_graph_api_error() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/nodes/employees").mock(
        return_value=Response(
            400,
            json={
                "error": "Invalid query",
                "available": ["sort", "limit"],
                "filterable_fields": ["grade", "location"],
            },
        )
    )

    async with GraphApiClient(api_url, "secret-token") as client:
        with pytest.raises(GraphApiError) as exc_info:
            await client.fetch_list("/v1/nodes/employees")

    error = exc_info.value
    assert error.status_code == 400
    assert error.error == "Invalid query"
    assert error.available == ["sort", "limit"]
    assert error.filterable_fields == ["grade", "location"]
