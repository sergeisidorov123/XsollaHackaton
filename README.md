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

## Покрытие роутов

Подход — **гибрид**: универсальные инструменты (`list_nodes` / `get_node` / `list_relationships`)
закрывают **ядро** через реальное API; периферия отдаётся `MockProvider` в той же форме envelope.
Источник данных переключает `MOCK_MODE` (`off` | `non_core` — дефолт | `all`).

Баланс: **22** реальных + **47** моковых + **1** не-обёрнутый = **70** роутов API.

### ✅ Реальное API — ядро (22 роута)

**Служебные (4)**

| Роут | Инструмент |
|---|---|
| `GET /health` | `health` |
| `GET /v1/schema` | `get_graph_schema` |
| `GET /v1/stats` | `get_graph_stats` |
| `GET /v1/metrics/daily` | `aggregate_metrics` |

**Узлы — 6 типов × {list, get by id} = 12 роутов** (`list_nodes` / `get_node`)

`employees` (Employee) · `departments` (Department) · `projects` (Project) · `skills` (Skill) · `products` (Product) · `publishers` (Publisher)

**Связи — 6 типов = 6 роутов** (`list_relationships`)

| Роут | Тип | From → To |
|---|---|---|
| `reports-to` | REPORTS_TO | Employee → Employee |
| `works-in` | WORKS_IN | Employee → Department |
| `has-skill` | HAS_SKILL | Employee → Skill (`props.level`) |
| `contributes-to` | CONTRIBUTES_TO | Employee → Project (`props`) |
| `publishes` | PUBLISHES | Publisher → Product |
| `delivers` | DELIVERS | Project → Product |

**Доменные** (композиция ядра за один вызов): `get_org_chart`, `get_employee_skills`, `get_product_performance`.

### 🟡 Моки — периферия (47 роутов)

Обслуживаются `MockProvider` при `MOCK_MODE=non_core`/`all` (фикстуры в форме реального envelope);
к живому API на MVP **не подключены**.

**Узлы — 12 типов × {list, get} = 24 роута**

`tech-stacks` · `certificates` · `open-positions` · `repositories` · `absences` · `metrics`¹ · `accounts` · `orders` · `payments` · `reviews` · `comments` · `tickets`

**Связи — 23 типа = 23 роута**

`mentors` · `specializes-in` · `earned` · `maintains` · `away` · `owns` · `needs` · `needs-skill` · `requires-skill` · `uses-technology` · `has-repo` · `depends-on` · `prerequisite-of` · `has-metric` · `placed` · `contains` · `paid-with` · `wrote-review` · `reviews` · `opened` · `concerns` · `assigned-to` · `has-comment`

¹ Узел `metrics` (сырые строки `MetricDaily`, list/get) — **моковый**; при этом агрегация `GET /v1/metrics/daily` (`aggregate_metrics`) — **реальная**. Это разные роуты.

### ⚪ Не оборачивается (1 роут)

`GET /v1/openapi.json` — сама спецификация API (лежит в репозитории как `openapi.json`, источник истины).

> Перенос типа из мок-списка в ядро — отдельными фазами (см. [PLAN.md](PLAN.md)): добавить путь в core-энам (`constants.py`) и покрыть тестами.
