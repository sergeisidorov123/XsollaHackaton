# Архитектура проекта

MCP-сервер, оборачивающий read-only Neo4j-граф API (см. [API.md](./API.md)) в набор MCP-инструментов.
Стек — Python + FastMCP 3.x. Ответы API кэшируются в Redis. Подход к инструментам — **гибрид**: универсальные (generic) + доменные (domain) инструменты. На MVP покрываем **ядро** API (6 узлов, 6 связей, служебные), остальные роуты — через **мок-слой**.

## Принципы

1. **Тонкий транспортный слой, толстый сервисный.** FastMCP-инструменты — только объявление сигнатур и валидация; вся логика вызова API — в сервисном слое.
2. **Один HTTP-клиент.** Единая `httpx.AsyncClient` с Bearer-авторизацией, ретраями и маппингом ошибок. Инструменты не ходят в сеть напрямую.
3. **Гибрид, не 1:1.** Не плодим 70 инструментов. Универсальные закрывают CRUD-подобный доступ к ядру, доменные — частые графовые сценарии.
4. **Ядро сейчас, остальное — моки.** Non-core роуты отдаёт мок-провайдер, чтобы поверхность была демонстрируемой до полной интеграции. Переключение реальный/мок — через конфиг.
5. **Read-only + кэш.** Никаких мутаций. Ответы API кэшируются в Redis (см. раздел ниже); мутаций нет → инвалидация не нужна.
6. **Два транспорта.** stdio (локальные клиенты) и Streamable HTTP (удалённый деплой) — выбор флагом/env.

## Слои

```
┌──────────────────────────────────────────────────────────┐
│  MCP client (Claude Desktop / IDE / HTTP-клиент)          │
└───────────────┬──────────────────────────────────────────┘
                │  stdio | Streamable HTTP (/mcp)
┌───────────────▼──────────────────────────────────────────┐
│  Transport (__main__.py)  — выбор транспорта по env/флагу │
├──────────────────────────────────────────────────────────┤
│  MCP tools (tools/)  — @mcp.tool, типы, docstring-схемы   │
│    generic.py · service.py · domain.py                    │
├──────────────────────────────────────────────────────────┤
│  Service layer  — бизнес-логика, композиция вызовов,      │
│                   пагинация, сборка доменных ответов      │
├──────────────────────────────────────────────────────────┤
│  Service layer  — бизнес-логика, композиция вызовов,      │
│                   пагинация, сборка доменных ответов      │
├──────────────────────────────────────────────────────────┤
│  Cache (cache.py) — Redis read-through: key=path+query,   │
│                     TTL; miss / Redis down → идём в клиент │
├───────────────┬───────────────────────┬──────────────────┤
│  GraphApiClient (client.py)           │  MockProvider     │
│   httpx.AsyncClient(trust_env=False)  │  (mocks/)         │
│   + Bearer + retry + error-map        │  fixtures/*.json  │
└───────────────┬───────────────────────┴──────────────────┘
                │  HTTPS + Authorization: Bearer …
┌───────────────▼──────────────────────────────────────────┐
│  Внешнее API (Neo4j graph, Cloud Run)                     │
└──────────────────────────────────────────────────────────┘
```

**Поток данных (реальный путь):**
MCP client → transport → tool (валидация аргументов) → service → `GraphApiClient` (инъекция Bearer, httpx) → API → JSON envelope → pydantic-модель → tool возвращает объект → MCP client.

**Мок-путь:** service → `MockProvider` (по конфигу `MOCK_MODE`) → fixtures/*.json → та же форма ответа.

## Структура каталогов

```
Xsolla/
├── CLAUDE.md                    # инструкции для работы в репозитории
├── PLAN.md                      # план реализации по фазам
├── README.md                    # запуск/подключение (для людей)
├── openapi.json                 # источник истины по API (reference)
├── pyproject.toml               # проект + зависимости (uv)
├── uv.lock
├── .env.example                 # шаблон конфигурации
├── .gitignore
├── Dockerfile                   # образ для HTTP-деплоя
├── docker-compose.yml           # локальный Redis для кэша
├── .python-version              # управляемый uv Python (3.12)
├── docs/
│   ├── API.md                   # краткое описание API
│   └── ARCHITECTURE.md          # этот файл
├── src/
│   └── graph_mcp/
│       ├── __init__.py
│       ├── __main__.py          # entrypoint: читает конфиг, mcp.run(transport=…)
│       ├── server.py            # FastMCP instance + регистрация всех инструментов
│       ├── config.py            # pydantic-settings: base_url, token, transport, host, port, mock_mode
│       ├── client.py            # GraphApiClient: httpx(trust_env=False), auth, retry, error-map, пагинация
│       ├── cache.py             # Redis read-through кэш + graceful degradation
│       ├── models.py            # pydantic-модели узлов/рёбер + envelope + MetricAggregate + Error
│       ├── constants.py         # CORE_NODE_TYPES, CORE_REL_TYPES, path-мапы, enum'ы
│       ├── tools/
│       │   ├── __init__.py      # register_all(mcp, deps)
│       │   ├── generic.py       # list_nodes, get_node, list_relationships
│       │   ├── service.py       # get_schema, get_stats, aggregate_metrics, health
│       │   └── domain.py        # get_org_chart, get_employee_skills, get_product_performance
│       └── mocks/
│           ├── __init__.py      # MockProvider
│           └── fixtures/        # *.json для non-core роутов
└── tests/
    ├── conftest.py              # фикстуры respx/pytest-httpx, тестовый клиент
    ├── test_client.py           # auth, ретраи, маппинг ошибок, пагинация
    ├── test_generic_tools.py    # list/get узлов и связей
    ├── test_domain_tools.py     # org_chart, employee_skills, product_performance
    └── test_mocks.py            # мок-провайдер для non-core
```

## Набор инструментов (MVP)

### Универсальные (generic) — реальное API, только ядро

| Инструмент | Сигнатура (упрощённо) | Эндпоинт |
|---|---|---|
| `list_nodes` | `(node_type: CoreNodeType, q?, sort?, limit=50, cursor?, filters?: dict)` | `GET /v1/nodes/{type}` |
| `get_node` | `(node_type: CoreNodeType, id: str)` | `GET /v1/nodes/{type}/{id}` |
| `list_relationships` | `(rel_type: CoreRelType, from_id?, to_id?, sort?, limit=50, cursor?)` | `GET /v1/relationships/{name}` |

- `node_type`/`rel_type` — `Literal`-энам из ядра (валидация на входе, понятная схема для LLM).
- `from_id`/`to_id` маппятся на query `from`/`to` (обход зарезервированного слова).
- Дефолт `limit` занижен (≈50) относительно API (500), чтобы не переполнять контекст LLM; `next_cursor` возвращается для догрузки.

### Служебные (service)

| Инструмент | Эндпоинт | Заметки |
|---|---|---|
| `get_graph_schema` | `GET /v1/schema` | кэш (read-only, редко меняется) |
| `get_graph_stats` | `GET /v1/stats` | кэш |
| `aggregate_metrics` | `GET /v1/metrics/daily` | `measure`/`group_by` как `Literal` |
| `health` | `GET /health` | без авторизации |

### Доменные (domain) — композиция нескольких вызовов

| Инструмент | Что делает | Использует |
|---|---|---|
| `get_org_chart` | Оргструктура вокруг сотрудника (вверх/вниз по REPORTS_TO, глубина `depth`) | `reports-to` + `employees` |
| `get_employee_skills` | Навыки сотрудника с уровнем (`props.level`) и категорией | `has-skill` + `skills` |
| `get_product_performance` | Динамика метрик продукта за период | `metrics/daily` + `products` |

## Мок-слой (non-core роуты)

- Остальные 12 типов узлов и 23 типа связей (support/commerce и периферия) на MVP **не подключаются к живому API**, а обслуживаются `MockProvider`.
- Фикстуры — небольшие реалистичные JSON в форме реального envelope (можно нарезать из живого API один раз и сохранить в `mocks/fixtures/`).
- Режим задаётся `MOCK_MODE`:
  - `off` — только реальное API (доступны лишь core-инструменты);
  - `non_core` — ядро из API, периферия из моков (**дефолт для демо**);
  - `all` — всё из моков (офлайн-режим, тесты без сети).
- `MockProvider` и `GraphApiClient` реализуют один интерфейс `fetch_list`/`fetch_node`, так что сервисный слой не знает, откуда данные.

## Кэширование (Redis)

Внешнее API строго read-only, поэтому кэш — простой **read-through** без инвалидации.

- **Слой `cache.py`** сидит между сервисом и `GraphApiClient`: на запрос сначала смотрит в Redis, при промахе идёт в клиент и кладёт ответ с TTL.
- **Ключ** = `{CACHE_PREFIX}:{метод}:{путь}?{отсортированные query}`. Сортировка параметров даёт стабильный ключ независимо от их порядка.
- **Значение** — сырой JSON ответа (envelope/узел/агрегат). Сериализация — `json`.
- **TTL**: `CACHE_TTL_SCHEMA` (по умолчанию 1 ч) для `/v1/schema` и `/v1/stats`; `CACHE_TTL_DEFAULT` (5 мин) для списков, узлов по id и `metrics/daily`.
- **Graceful degradation** — главное свойство: при недоступности Redis (или `CACHE_ENABLED=false`) слой логирует предупреждение и прозрачно проксирует в клиент. Кэш **никогда** не должен ронять запрос. Ошибки get by id (`404`) и `400` **не кэшируем**.
- **Клиент Redis** — `redis.asyncio` (пул подключений на процесс), одна фабрика рядом с фабрикой `GraphApiClient`.

## Конфигурация (env)

| Переменная | Дефолт | Назначение |
|---|---|---|
| `GRAPH_API_BASE_URL` | `https://…run.app` | база внешнего API |
| `GRAPH_API_TOKEN` | — (обязательно) | Bearer-токен |
| `MCP_TRANSPORT` | `stdio` | `stdio` \| `http` |
| `MCP_HOST` | `127.0.0.1` | хост для HTTP |
| `MCP_PORT` | `8000` | порт для HTTP (на Cloud Run брать из `PORT`) |
| `MOCK_MODE` | `non_core` | `off` \| `non_core` \| `all` |
| `HTTP_TIMEOUT` | `30` | таймаут запроса, сек |
| `LOG_LEVEL` | `INFO` | уровень логирования (в stderr, не stdout — важно для stdio!) |
| `REDIS_URL` | `redis://localhost:6379/0` | адрес Redis для кэша |
| `CACHE_ENABLED` | `true` | глобальный выключатель кэша |
| `CACHE_TTL_DEFAULT` | `300` | TTL (сек) для списков/узлов/агрегатов |
| `CACHE_TTL_SCHEMA` | `3600` | TTL (сек) для `schema`/`stats` |
| `CACHE_PREFIX` | `graphmcp` | префикс ключей в Redis |

## Обработка ошибок

- `GraphApiClient` ловит `httpx.HTTPStatusError` и мапит:
  - `401` → понятное «проверьте GRAPH_API_TOKEN»;
  - `400` → пробрасывает `Error.error` + `available`/`filterable_fields` в текст (LLM сам исправит вызов);
  - `404` (get by id) → `None`/чёткое «не найдено»;
  - `5xx`/сетевые → ретрай (экспоненциальный бэкофф, 2–3 попытки), затем понятная ошибка.
- FastMCP отдаёт исключения инструмента как tool error клиенту; сообщения делаем самодостаточными.

## Транспорт и деплой

- **stdio:** `python -m graph_mcp` → `mcp.run()`. Подключение в Claude Desktop через `command: uv, args: [run, …]`. Логи только в stderr.
- **HTTP:** `MCP_TRANSPORT=http python -m graph_mcp` → `mcp.run(transport="http", host, port)`, эндпоинт `/mcp`. Для Cloud Run — `Dockerfile`, порт из `PORT`.
- Локальная отладка — `fastmcp dev` (MCP Inspector).
