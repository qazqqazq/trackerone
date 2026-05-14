# taskdesk

Небольшой issue tracker API на FastAPI. Писал как pet-проект, чтобы потренировать async SQLAlchemy, JWT и нормальную раскладку по слоям — не как учебный todo за 20 минут.

## Стек

- Python 3.12, FastAPI, Pydantic v2
- PostgreSQL + SQLAlchemy 2 (async)
- Redis (refresh tokens, rate limit)
- Alembic, Docker Compose
- pytest + httpx

## Быстрый старт (Docker)

```bash
cp .env.example .env
docker compose up --build
```

API: http://localhost:8000  
Swagger: http://localhost:8000/docs

После первого запуска можно накатить демо-данные:

```bash
docker compose exec api python -m scripts.seed
```

Логины после seed:
- `admin@taskdesk.local` / `admin12345` (роль admin)
- `demo@taskdesk.local` / `demo12345` (обычный user)

## Локально без Docker

Нужны PostgreSQL 16 и Redis.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

## Примеры запросов

Регистрация:

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"me@mail.ru","username":"me","password":"secret12345"}'
```

Логин:

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"me@mail.ru","password":"secret12345"}'
```

Создать задачу (подставь access_token):

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Починить фильтр","priority":"high","tag_ids":[1]}'
```

Список с фильтрами и пагинацией:

```bash
curl "http://localhost:8000/api/v1/tasks?page=1&per_page=20&status=open&search=фильтр" \
  -H "Authorization: Bearer <access_token>"
```

Refresh / logout:

```bash
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh>"}'

curl -X POST http://localhost:8000/api/v1/auth/logout \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh>"}'
```

## Структура

```
app/
  api/          # роуты, deps
  core/         # settings, jwt, logging
  db/           # engine, session
  models/       # ORM
  repositories/ # доступ к данным
  services/     # бизнес-логика
  schemas/      # pydantic
  middleware/   # request id, logging, rate limit
  utils/
alembic/
scripts/        # seed
tests/
```

Архитектура простая: роут → service → repository → БД. FastAPI DI прокидывает сессию и redis. Сознательно не тащил CQRS/event bus — для этого размера проекта было бы лишним.

## Роли

| Роль  | Что может |
|-------|-----------|
| user  | CRUD своих задач, читать назначенные |
| admin | все задачи, управление тегами |

## Тесты

```bash
pip install -e ".[dev]"
pytest -v
```

## pre-commit

```bash
pre-commit install
pre-commit run --all-files
```

## Известные ограничения

Честно про то, что пока не идеально:

1. **Поиск** — обычный `ILIKE`, без full-text. На больших таблицах будет тормозить; для прода я бы добавил `pg_trgm` или отдельный поисковик.
2. **Rate limit** — счётчик на IP, без учёта авторизованного пользователя. За NAT все сидят в одном лимите.
3. **Logout** — инвалидирует только refresh token. Access живёт до истечения TTL (15 мин) — для pet-проекта ок, в бою нужен blacklist или короткий access.
4. **Нет Alembic autogenerate в CI** — миграции пишу руками, один раз уже забыл синхронизировать enum с моделью.
5. **Теги только для admin** — спорное решение, но так проще не ловить спам имён тегов.
6. **Нет soft delete** у задач — удаление физическое.

## Healthcheck

`GET /health` — проверяет postgres и redis, отдаёт `ok` или `degraded`.

## Лицензия

MIT — делай что хочешь, mention не обязателен.
