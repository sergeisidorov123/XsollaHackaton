# PLAN.md — план реализации MCP-сервера

Цель: обернуть внешнее read-only API графа Neo4j в MCP-инструменты (Python + FastMCP 3.x),
транспорты stdio + Streamable HTTP, кэш ответов в Redis. Подход — **гибрид** (generic + domain).
MVP покрывает **ядро** API, периферия — через **мок-слой**.

Контекст: [docs/API.md](docs/API.md) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [CLAUDE.md](CLAUDE.md)

## Scope MVP

**Core-узлы (6):** Employee, Department, Project, Skill, Product, Publisher
**Core-связи (6):** REPORTS_TO, WORKS_IN, HAS_SKILL, CONTRIBUTES_TO, PUBLISHES, DELIVERS
**Служебные (4):** `/v1/schema`, `/v1/stats`, `/v1/metrics/daily`, `/health`
**Domain-инструменты (3):** `get_org_chart`, `get_employee_skills`, `get_product_performance`

**Вне MVP (→ моки):** остальные 12 типов узлов и 23 типа связей (support/commerce и периферия).
Полное реальное покрытие — пост-MVP, по фазам (перенос типа из мок-списка в core-энам).

## Итоговый набор инструментов MVP (13)

| # | Инструмент | Тип | Эндпоинт(ы) |
|---|---|---|---|
| 1 | `list_nodes` | generic | `GET /v1/nodes/{core_type}` |
| 2 | `get_node` | generic | `GET /v1/nodes/{core_type}/{id}` |
| 3 | `list_relationships` | generic | `GET /v1/relationships/{core_name}` |
| 4 | `get_graph_schema` | service | `GET /v1/schema` |
| 5 | `get_graph_stats` | service | `GET /v1/stats` |
| 6 | `aggregate_metrics` | service | `GET /v1/metrics/daily` |
| 7 | `health` | service | `GET /health` |
| 8 | `get_org_chart` | domain | `reports-to` + `employees` |
| 9 | `get_employee_skills` | domain | `has-skill` + `skills` |
| 10 | `get_product_performance` | domain | `metrics/daily` + `products` |
| 11–13 | мок-инструменты периферии | mock | fixtures (см. Фаза 5) |

---

## Фазы

### Фаза 0 — Bootstrap проекта ✅ ГОТОВО
- [x] `pyproject.toml` (uv, src-layout, hatchling), пакет `src/graph_mcp/`, `uv sync`.
- [x] Управляемый uv Python 3.12 (`.python-version`, `uv python install 3.12`).
- [x] Зависимости: `fastmcp` (→ 3.4.7), `httpx`, `pydantic`, `pydantic-settings`, `redis[hiredis]`; dev: `pytest`, `pytest-asyncio`, `respx`, `ruff`, `mypy`.
- [x] `config.py` (pydantic-settings, вкл. Redis-поля) + `.env.example` + `.gitignore` + `docker-compose.yml` (Redis) + `README.md`.
- [x] `constants.py`: `ALL_/CORE_NODE_TYPES`, `ALL_/CORE_REL_TYPES` (+ `RelMeta`), enum'ы (`MEASURES`, `GROUP_BY`, `SKILL_LEVELS`).
- [x] `server.py` (FastMCP instance) и `__main__.py` (выбор транспорта + флаг `--check`, `show_banner=False`).
- **Готово:** оба транспорта поднимаются без ошибок — `--check` OK, stdio стартует, HTTP слушает `/mcp`.
- **Находки среды** (учтены в CLAUDE.md → «Нюансы среды»):
  - `fastmcp` разрешился в **3.x**, где `mcp.run(transport, show_banner, **transport_kwargs)`; host/port идут в `**transport_kwargs`.
  - Баннер FastMCP на старте ходит на PyPI → падает за socks-прокси; запускаем с `show_banner=False`.
  - httpx с дефолтным `trust_env=True` падает на `all_proxy=socks://…`; прямой доступ работает с `trust_env=False` (`/health` → 204).

### Фаза 1 — HTTP-клиент, кэш и модели ✅ ГОТОВО
- [x] `client.py` — `GraphApiClient` на `httpx.AsyncClient(trust_env=False)`: базовый URL, инъекция `Authorization: Bearer`, таймаут.
- [x] Ретраи (экспоненц. бэкофф на 5xx/сетевые, 2–3 попытки) и маппинг ошибок (`401`/`400`+`available`/`filterable_fields`/`404`).
- [x] Хелпер пагинации (`limit`/`offset`/`cursor`/`sort`/`q` + сбор `next_cursor`).
- [x] `cache.py` — Redis read-through (`redis.asyncio`): ключ `prefix:метод:путь?sorted_query`, TTL (`schema`/`stats` vs остальное), **graceful degradation** при недоступности Redis; `404`/`400` не кэшируем.
- [x] `models.py` — pydantic-модели core-узлов, рёбер (с `props`), `ListEnvelope[T]`, `MetricAggregate`, `Error`.
- [x] Единый интерфейс `fetch_list`/`fetch_node` (общий для реального клиента и мок-провайдера).
- **Готово, когда:** `test_client.py` (respx) проверяет auth-заголовок, ретрай, маппинг ошибок, парсинг envelope; `test_cache.py` — hit/miss и работу при «упавшем» Redis.

### Фаза 2 — Служебные инструменты
- [ ] `get_graph_schema`, `get_graph_stats` (+ кэш в памяти), `aggregate_metrics` (Literal-энамы), `health`.
- **Готово, когда:** инструменты видны в `fastmcp dev` и возвращают корректные данные; покрыты тестами.

### Фаза 3 — Универсальные инструменты (ядро)
- [ ] `list_nodes(node_type: Literal[...core...], q?, sort?, limit=50, cursor?, filters?)`.
- [ ] `get_node(node_type, id)` (404 → чёткое «не найдено»).
- [ ] `list_relationships(rel_type: Literal[...core...], from_id?, to_id?, sort?, limit=50, cursor?)`.
- [ ] Занижённый дефолт `limit`, проброс `next_cursor`, `from_id`/`to_id`→`from`/`to`.
- **Готово, когда:** для всех 6 core-узлов и 6 core-связей list/get работают против живого API; тесты на respx-моках.

### Фаза 4 — Доменные инструменты
- [ ] `get_org_chart(employee_id, depth=1, direction="down"|"up")` — обход REPORTS_TO + подтяжка Employee.
- [ ] `get_employee_skills(employee_id)` — HAS_SKILL (`props.level`) + join Skill (name/category).
- [ ] `get_product_performance(product_id, measure?, date_from?, date_to?)` — metrics/daily + мета продукта.
- **Готово, когда:** каждый инструмент отдаёт собранный ответ за один вызов LLM; тесты на композицию.

### Фаза 5 — Мок-слой (периферия)
- [ ] `MockProvider` с тем же интерфейсом `fetch_list`/`fetch_node`.
- [ ] Фикстуры `mocks/fixtures/*.json` в форме реального envelope (нарезать из живого API один раз).
- [ ] Переключатель `MOCK_MODE` (`off`|`non_core`|`all`); дефолт `non_core`.
- [ ] Несколько мок-инструментов для показательных периферийных сущностей (напр. tickets, reviews, orders) — помечены как mock в описании.
- **Готово, когда:** при `MOCK_MODE=all` сервер работает офлайн; при `non_core` ядро идёт в API, периферия — из моков.

### Фаза 6 — Транспорты и подключение клиентов
- [ ] `__main__.py`: выбор транспорта по `MCP_TRANSPORT` → `mcp.run()` / `mcp.run(transport="http", host, port)`.
- [ ] Пример конфига Claude Desktop (stdio) и инструкция HTTP-подключения (`/mcp`) в `README.md`.
- **Готово, когда:** сервер поднимается в обоих режимах; ручная проверка вызова инструмента в каждом.

### Фаза 7 — Тесты и качество
- [ ] Юнит-тесты клиента, generic-, domain- и мок-инструментов (respx).
- [ ] `ruff check`/`ruff format` и `mypy src` — чисто.
- [ ] Мини-«смоук» против живого API (опционально, с реальным токеном, вне CI).
- **Готово, когда:** `uv run pytest` зелёный, линт/типы чистые.

### Фаза 8 — Деплой и документация
- [ ] `Dockerfile` (python:3.12-slim, HTTP-режим, порт из `PORT`).
- [ ] `README.md`: запуск, env, подключение клиентов, режимы моков.
- [ ] (Опц.) деплой HTTP-варианта (Cloud Run/контейнер) для веб-демо.
- **Готово, когда:** образ собирается и отвечает на `/mcp`; README воспроизводим.

---

## Критерии приёмки MVP

- 13 инструментов зарегистрированы и видны в MCP Inspector.
- Ядро (6 узлов + 6 связей + служебные + 3 domain) работает против живого API.
- Периферия отдаётся моками; `MOCK_MODE` переключает источник.
- Оба транспорта (stdio, HTTP) запускаются флагом/env.
- Кэш Redis работает (hit/miss по TTL) и не роняет запрос при недоступности Redis.
- Токен только через env; в stdout нет посторонних логов.
- Тесты/линт/типы зелёные; docs актуальны.

## Риски и решения

| Риск | Решение |
|---|---|
| Python 3.14 в системе — возможны отсутствующие колёса | ✅ Решено: uv-managed 3.12 (`.python-version`), `uv sync` прошёл |
| socks-прокси среды (`all_proxy`) роняет httpx и баннер FastMCP | ✅ `trust_env=False` в клиенте; `show_banner=False` при запуске |
| Redis недоступен | Graceful degradation в `cache.py` — прозрачный проход в API, запрос не падает |
| Большие коллекции (orders 6k, contains ~12k, metrics 7.2k) переполнят контекст | Занижённый `limit`, cursor-пагинация, не разворачивать всё сразу |
| 70 эндпоинтов → соблазн 1:1 | Держаться гибрида; периферия через generic-энам/моки, а не по инструменту на роут |
| Логи в stdout ломают stdio | Логирование только в stderr; проверка в Фазе 6 |
| Смена контракта API | `openapi.json` — источник истины; перекачивать и сверять модели |

## Пост-MVP (вне текущего объёма)

- Полное реальное покрытие оставшихся узлов/связей (перенос из моков в core-энам по мере надобности).
- Расширенные графовые обходы (пути, соседи N-го порядка), ресурсы/подсказки MCP (`resources`, `prompts`).
- Кэш с TTL для тяжёлых агрегатов, лимиты/квоты, метрики сервера.
- Проброс пользовательского токена (per-request auth) для многопользовательского HTTP-деплоя.
