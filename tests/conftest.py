import pytest

from graph_mcp.config import reset_settings


@pytest.fixture(autouse=True)
def app_env_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOCK_MODE", "off")
    monkeypatch.setenv("GRAPH_API_BASE_URL", "https://example.com")
    monkeypatch.setenv("GRAPH_API_TOKEN", "token")
    reset_settings()
    yield
    reset_settings()
