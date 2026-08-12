import pytest

from graph_mcp.config import get_settings
from graph_mcp.service import get_node, list_nodes


@pytest.mark.asyncio
async def test_mock_mode_non_core_uses_fixture_for_peripheral_node() -> None:
    api_url = "https://example.com"

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        patch.setenv("MOCK_MODE", "non_core")
        get_settings.cache_clear()
        result = await list_nodes("tech-stacks", limit=1)

    assert result["count"] == 1
    assert result["items"][0]["id"] == "tech-1"


@pytest.mark.asyncio
async def test_mock_mode_all_uses_mock_provider_for_node() -> None:
    api_url = "https://example.com"

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GRAPH_API_BASE_URL", api_url)
        patch.setenv("GRAPH_API_TOKEN", "token")
        patch.setenv("MOCK_MODE", "all")
        get_settings.cache_clear()
        result = await get_node("employees", "emp-1")

    assert result["id"] == "emp-1"
