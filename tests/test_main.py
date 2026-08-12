import importlib
import sys

from graph_mcp.config import reset_settings


def test_main_check_prints_ok(monkeypatch, capsys) -> None:
    monkeypatch.setenv("MCP_TRANSPORT", "stdio")
    monkeypatch.setenv("GRAPH_API_BASE_URL", "https://example.com")
    monkeypatch.setenv("GRAPH_API_TOKEN", "token")
    reset_settings()
    monkeypatch.setattr(sys, "argv", ["python", "--check"])

    import graph_mcp.__main__ as main_module

    importlib.reload(main_module)
    main_module.main()

    captured = capsys.readouterr()
    assert "graph-mcp OK" in captured.out


def test_main_http_transport_calls_mcp_run(monkeypatch) -> None:
    monkeypatch.setenv("MCP_TRANSPORT", "http")
    monkeypatch.setenv("MCP_HOST", "0.0.0.0")
    monkeypatch.setenv("MCP_PORT", "1234")
    monkeypatch.setenv("GRAPH_API_BASE_URL", "https://example.com")
    monkeypatch.setenv("GRAPH_API_TOKEN", "token")
    reset_settings()
    monkeypatch.setattr(sys, "argv", ["python"])

    import graph_mcp.__main__ as main_module

    importlib.reload(main_module)
    called: list[tuple[tuple[object, ...], dict[str, object]]] = []

    def fake_run(*args: object, **kwargs: object) -> None:
        called.append((args, kwargs))

    monkeypatch.setattr(main_module.mcp, "run", fake_run)
    main_module.main()

    assert called == [
        (
            (),
            {
                "transport": "http",
                "host": "0.0.0.0",
                "port": 1234,
                "show_banner": False,
            },
        )
    ]
