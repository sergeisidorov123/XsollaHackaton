# Краткое описание внешнего API

> Источник истины — `openapi.json` (OpenAPI 3.1.0), лежит в корне репозитория.
> Этот файл — человекочитаемая выжимка для проектирования MCP-обёртки.

## Общее

| | |
|---|---|
| **Название** | Hackathon Neo4j 2026 test data |
| **Назначение** | Read-only доступ к синтетическому графу: организация + каталог игр + коммерция |
| **База данных** | Neo4j (граф узлов и связей) |
| **Base URL** | `https://hackathon-neo4j-2026-ymnmap7mja-uc.a.run.app` |
| **Версия** | 1.0.0 |
| **Эндпоинтов** | 70 (все — `GET`, только чтение) |
| **Формат** | JSON |

## Авторизация

HTTP Bearer (`securitySchemes.bearerAuth`), обязателен для всех путей, кроме `/health`.

```
Authorization: Bearer <GRAPH_API_TOKEN>
```

Без токена → `401`. Токен хранить в переменной окружения (`GRAPH_API_TOKEN`), **не коммитить**.

## Три семейства эндпоинтов

### 1. Служебные (5)

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/health` | Liveness-проверка (без авторизации) |
| GET | `/v1/schema` | Типы узлов и связей с их свойствами (`{nodes:[...], relationships:[...]}`) |
| GET | `/v1/stats` | Счётчики по каждому лейблу и типу связи |
| GET | `/v1/metrics/daily` | **Агрегация** метрик продукта (bucketed, не постранично) |
| GET | `/v1/openapi.json` | Сам этот документ |

### 2. Узлы (18 типов × {list, get by id} = 36 эндпоинтов)

Шаблон: `GET /v1/nodes/{type}` (список) и `GET /v1/nodes/{type}/{id}` (один по id).

| Путь (`type`) | Лейбл | Кол-во* | Ключевые свойства |
|---|---|---:|---|
| `employees` | Employee | 1500 | id, name, email, title, grade (L1..L8), location, hired_at, fte |
| `departments` | Department | 12 | id, name |
| `projects` | Project | 200 | id, title, status, priority, started_at, target_date |
| `skills` | Skill | 60 | id, name, category |
| `tech-stacks` | TechStack | 35 | id, name, category |
| `certificates` | Certificate | 20 | id, name, issuer |
| `open-positions` | OpenPosition | 37 | id, role, title, grade, location, allocation_percent, opened_at |
| `repositories` | Repository | 90 | id, name, language |
| `absences` | Absence | 1383 | id, kind, from, to |
| `products` | Product | 220 | id, title, kind, genre, platform, status, price_usd, released_at |
| `publishers` | Publisher | 40 | id, name, country, tier, founded_year |
| `metrics` | MetricDaily | 7200 | id, product_id, day, active_users, installs, revenue_usd, crashes, refunds |
| `accounts` | Account | 3000 | id, display_name, email, country, status, created_at |
| `orders` | Order | 6000 | id, status, total_usd, placed_at |
| `payments` | Payment | 5472 | id, method, amount_usd, status, processed_at |
| `reviews` | Review | 4000 | id, rating, body, language, created_at |
| `comments` | Comment | 3093 | id, body, author_kind, sequence, created_at |
| `tickets` | Ticket | 900 | id, subject, category, priority, status, opened_at, resolved_at |

\* Кол-во из живого `/v1/stats` на момент обследования.

### 3. Связи (29 типов = 29 эндпоинтов)

Шаблон: `GET /v1/relationships/{name}`. Элемент связи — `{from, to}`, у части есть `props`.

| Путь (`name`) | Тип связи | From → To | props |
|---|---|---|:---:|
| `reports-to` | REPORTS_TO | Employee → Employee | — |
| `works-in` | WORKS_IN | Employee → Department | — |
| `has-skill` | HAS_SKILL | Employee → Skill | ✅ `level` |
| `contributes-to` | CONTRIBUTES_TO | Employee → Project | ✅ |
| `mentors` | MENTORS | Employee → Employee | ✅ |
| `specializes-in` | SPECIALIZES_IN | Employee → TechStack | — |
| `earned` | EARNED | Employee → Certificate | ✅ |
| `maintains` | MAINTAINS | Employee → Repository | — |
| `away` | AWAY | Employee → Absence | — |
| `owns` | OWNS | Department → Project | — |
| `delivers` | DELIVERS | Project → Product | — |
| `needs` | NEEDS | Project → OpenPosition | — |
| `needs-skill` | NEEDS_SKILL | OpenPosition → Skill | ✅ |
| `requires-skill` | REQUIRES_SKILL | Project → Skill | ✅ |
| `uses-technology` | USES_TECHNOLOGY | Project → TechStack | — |
| `has-repo` | HAS_REPO | Project → Repository | — |
| `depends-on` | DEPENDS_ON | Repository → Repository | — |
| `prerequisite-of` | PREREQUISITE_OF | Skill → Skill | — |
| `publishes` | PUBLISHES | Publisher → Product | — |
| `has-metric` | HAS_METRIC | Product → MetricDaily | — |
| `placed` | PLACED | Account → Order | — |
| `contains` | CONTAINS | Order → Product | ✅ |
| `paid-with` | PAID_WITH | Order → Payment | — |
| `wrote-review` | WROTE_REVIEW | Account → Review | — |
| `reviews` | REVIEWS | Review → Product | — |
| `opened` | OPENED | Account → Ticket | — |
| `concerns` | CONCERNS | Ticket → Product | — |
| `assigned-to` | ASSIGNED_TO | Ticket → Employee | — |
| `has-comment` | HAS_COMMENT | Ticket → Comment | — |

## Единый контракт списков (list + relationships)

**Query-параметры** (все опциональны):

| Параметр | Тип | Дефолт | Смысл |
|---|---|---|---|
| `limit` | int | 500 | Размер страницы |
| `offset` | int | 0 | Сколько пропустить |
| `cursor` | str | — | Id последнего виденного элемента (стабильная пагинация) |
| `sort` | str | — | Поле сортировки; префикс `-` = по убыванию |
| `q` | str | — | Подстрочный поиск по текстовым полям |
| *точечные фильтры* | str | — | Exact-match по полям сущности (напр. `grade`, `location`) |
| `from`, `to` | str | — | **Только связи:** фильтр по id конца/начала |

**Envelope ответа:**

```json
{
  "count": 1500,                 // размер всей отфильтрованной коллекции
  "limit": 1,
  "offset": 0,
  "next_cursor": "emp-0001",     // передать как cursor для следующей страницы; отсутствует на последней
  "items": [ { /* узел или ребро */ } ]
}
```

**Get by id:** `GET /v1/nodes/{type}/{id}` → объект сущности напрямую (не envelope).

## `metrics/daily` — агрегация

| Параметр | Enum / тип | Дефолт |
|---|---|---|
| `measure` | `active_users` \| `installs` \| `revenue_usd` \| `crashes` \| `refunds` | `revenue_usd` |
| `group_by` | `day` \| `product_id` | `day` |
| `product_id` | str | — (ограничить одним продуктом) |
| `from`, `to` | date (вкл. границы) | — |

**Ответ** (`MetricAggregate`):

```json
{ "measure": "revenue_usd", "group_by": "day", "total": 187779463.1,
  "rows": [ { "key": "2026-05-03", "value": 2423729.68 } ] }
```

Некорректные параметры → `400` + `Error`.

## Схема ошибки (`Error`)

```json
{
  "error": "message",              // обязательно
  "available": ["..."],            // напр. допустимые значения sort/фильтра
  "filterable_fields": ["..."]     // какие поля можно фильтровать
}
```

Поля `available` / `filterable_fields` полезно пробрасывать в текст ошибки MCP-инструмента — они подсказывают LLM, как исправить вызов.

## Замечания для реализации

- `from` / `to` — зарезервированное слово Python. В сигнатурах инструментов использовать `from_id` / `to_id` и маппить на query-параметры `from` / `to`.
- Фильтры **специфичны для эндпоинта**; общий `list_nodes` должен принимать `filters: dict[str, str]` и полагаться на `Error.filterable_fields` при ошибке.
- Для больших коллекций (orders 6000, metrics 7200, contains ~12k рёбер) предпочтительна cursor-пагинация; не тянуть всё сразу — по умолчанию отдавать первую страницу и `next_cursor`.
- Всё read-only: инструменты не мутируют данные; безопасно кэшировать `/v1/schema` и `/v1/stats`.
