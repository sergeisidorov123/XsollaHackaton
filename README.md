# graph-mcp

MCP-сервер (Python + FastMCP 2.x), оборачивающий read-only API графа Neo4j
(организация + каталог игр + коммерция) в MCP-инструменты. Транспорты: stdio и Streamable HTTP.

- Инструкции для разработки — [CLAUDE.md](CLAUDE.md)
- Описание API — [docs/API.md](docs/API.md)
- Архитектура — [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- План работ — [PLAN.md](PLAN.md)

## Быстрый старт

```bash
uv sync                                   # venv + зависимости (Python 3.12)
cp .env.example .env                      # заполнить GRAPH_API_TOKEN
docker compose up -d redis                # локальный Redis для кэша (опционально)

uv run python -m graph_mcp --check        # смоук-проверка загрузки
uv run python -m graph_mcp                # stdio
MCP_TRANSPORT=http uv run python -m graph_mcp   # HTTP на /mcp
```
