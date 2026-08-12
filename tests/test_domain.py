import pytest
import respx
from httpx import Response

from graph_mcp.service import get_employee_skills, get_org_chart, get_product_performance


@respx.mock
@pytest.mark.asyncio
async def test_get_org_chart_returns_tree() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/nodes/employees/emp-1").mock(
        return_value=Response(200, json={"id": "emp-1", "name": "Alice"})
    )
    respx.get(f"{api_url}/v1/relationships/reports-to").mock(
        return_value=Response(
            200,
            json={
                "count": 1,
                "limit": 50,
                "offset": 0,
                "items": [{"from": "emp-2", "to": "emp-1"}],
            },
        )
    )
    respx.get(f"{api_url}/v1/nodes/employees/emp-2").mock(
        return_value=Response(200, json={"id": "emp-2", "name": "Bob"})
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await get_org_chart("emp-1", depth=1, direction="down")

    assert result["employee"]["id"] == "emp-1"
    assert len(result["items"]) == 1
    assert result["items"][0]["employee"]["id"] == "emp-2"


@respx.mock
@pytest.mark.asyncio
async def test_get_employee_skills_returns_skills() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/relationships/has-skill").mock(
        return_value=Response(
            200,
            json={
                "count": 1,
                "limit": 50,
                "offset": 0,
                "items": [
                    {
                        "from": "emp-1",
                        "to": "skill-1",
                        "props": {"level": "Advanced"},
                    }
                ],
            },
        )
    )
    respx.get(f"{api_url}/v1/nodes/skills/skill-1").mock(
        return_value=Response(200, json={"id": "skill-1", "name": "Python"})
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await get_employee_skills("emp-1")

    assert result["employee_id"] == "emp-1"
    assert result["skills"][0]["skill"]["id"] == "skill-1"
    assert result["skills"][0]["level"] == "Advanced"


@respx.mock
@pytest.mark.asyncio
async def test_get_product_performance_returns_product_and_metrics() -> None:
    api_url = "https://example.com"
    respx.get(f"{api_url}/v1/nodes/products/prod-1").mock(
        return_value=Response(200, json={"id": "prod-1", "title": "Game"})
    )
    respx.get(f"{api_url}/v1/metrics/daily").mock(
        return_value=Response(
            200,
            json={
                "measure": "revenue_usd",
                "group_by": "day",
                "total": 500.0,
                "rows": [{"key": "2026-01-01", "value": 500.0}],
            },
        )
    )

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        result = await get_product_performance("prod-1")

    assert result["product"]["id"] == "prod-1"
    assert result["performance"]["total"] == 500.0
