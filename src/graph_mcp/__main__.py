"""Entrypoint: select transport from config and run the server.

Logging goes to stderr — in stdio mode stdout carries the MCP protocol, so any
stray stdout output breaks the transport.
"""

from __future__ import annotations

import logging
import sys

from .config import get_settings
from .server import mcp

logger = logging.getLogger("graph_mcp")


def _setup_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main() -> None:
    settings = get_settings()
    _setup_logging(settings.log_level)

    # Non-blocking boot check for smoke tests / CI: validates config + import.
    if "--check" in sys.argv:
        logger.info(
            "config OK: transport=%s mock_mode=%s cache_enabled=%s",
            settings.mcp_transport,
            settings.mock_mode,
            settings.cache_enabled,
        )
        print(f"graph-mcp OK (server={mcp.name})")
        return

    # show_banner=False disables FastMCP's startup banner, which also performs a
    # phone-home PyPI version check that can fail behind restricted proxies.
    if settings.mcp_transport == "http":
        logger.info("starting HTTP transport on %s:%s/mcp", settings.mcp_host, settings.mcp_port)
        mcp.run(transport="http", host=settings.mcp_host, port=settings.mcp_port, show_banner=False)
    else:
        logger.info("starting stdio transport")
        mcp.run(show_banner=False)


if __name__ == "__main__":
    main()
