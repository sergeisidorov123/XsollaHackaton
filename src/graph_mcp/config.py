"""Runtime configuration, loaded from environment / .env (pydantic-settings)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

Transport = Literal["stdio", "http"]
MockMode = Literal["off", "non_core", "all"]


class Settings(BaseSettings):
    """All configuration comes from env vars (or a local .env file)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # External graph API
    graph_api_base_url: str = "https://hackathon-neo4j-2026-ymnmap7mja-uc.a.run.app"
    graph_api_token: str = ""  # required for real calls; empty is fine in MOCK_MODE=all
    http_timeout: float = 30.0

    # MCP transport
    mcp_transport: Transport = "stdio"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8000

    # Data source
    mock_mode: MockMode = "non_core"

    # Redis cache
    redis_url: str = "redis://localhost:6379/0"
    cache_enabled: bool = True
    cache_ttl_default: int = 300  # seconds; lists, node fetches, metric aggregates
    cache_ttl_schema: int = 3600  # seconds; /v1/schema and /v1/stats (rarely change)
    cache_prefix: str = "graphmcp"

    # Logging (MUST go to stderr in stdio mode; see __main__)
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


def reset_settings() -> None:
    """Clear cached settings, useful for tests that modify env vars at runtime."""
    get_settings.cache_clear()
