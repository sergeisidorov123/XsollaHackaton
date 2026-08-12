from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import get_settings
from .models import GraphApiError


class MockProvider:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_dir = Path(__file__).resolve().parents[2] / "mocks" / "fixtures"
        self.base_dir = self.base_dir
        self.settings = settings

    async def __aenter__(self) -> "MockProvider":
        return self

    async def __aexit__(self, *args: Any) -> None:
        return None

    def _fixture_path(self, path: str) -> Path:
        normalized = path.lstrip("/")
        parts = normalized.split("/") if normalized else []
        if len(parts) >= 4 and parts[0] == "v1" and parts[1] in {"nodes", "relationships"}:
            fixture_dir = self.base_dir.joinpath(*parts[:3])
            return fixture_dir / f"{parts[3]}.json"

        if len(parts) >= 3 and parts[0] == "v1" and parts[1] == "metrics" and parts[2] == "daily":
            return self.base_dir / "v1" / "metrics" / "daily.json"

        if parts:
            return self.base_dir.joinpath(*parts).with_suffix(".json")

        return self.base_dir / "root.json"

    def _load_fixture(self, path: str) -> Any:
        fixture_path = self._fixture_path(path)
        if not fixture_path.exists():
            raise GraphApiError(404, f"Mock fixture not found for {path}")

        try:
            return json.loads(fixture_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise GraphApiError(500, f"Malformed mock fixture: {fixture_path}") from exc

    async def fetch_list(self, path: str, params: dict[str, Any] | None = None) -> Any:
        data = self._load_fixture(path)
        if params and isinstance(data, dict) and "items" in data:
            limit = params.get("limit")
            offset = params.get("offset") or 0
            if isinstance(limit, int) and isinstance(offset, int):
                items = data["items"]
                data = {**data, "items": items[offset : offset + limit]}
        return data

    async def fetch_node(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._load_fixture(path)
