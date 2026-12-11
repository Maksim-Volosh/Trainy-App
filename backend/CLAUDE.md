# Backend

Architecture and code rules for `backend/`. Product context is in the root `CLAUDE.md` and `docs/mvp.md` (stack: section 16, engine: section 8). Keep this file short: patterns and rules only, no changelog.

## Stack

FastAPI, SQLAlchemy 2 (async, `asyncpg`), PostgreSQL 16, Alembic, aiogram 3, Pydantic v2 + `pydantic-settings`. Dependencies are pinned to exact versions in `requirements.txt` (runtime) and `requirements-dev.txt` (`-r requirements.txt` + tests and linters). Quality: `ruff`, `mypy`, `pytest`.

## Layout

```
app/
  engine/            # recommendation rules: pure Python, imports nothing from the app except its own config dataclass
  domain/
    entities/        # dataclasses and the enums they use
    exceptions.py
    interfaces/      # repository ABCs, IUnitOfWork
    services/        # pure domain rules, no infrastructure
  application/
    use_cases/       # scenarios: orchestrate repositories, the engine and the unit of work
    services/        # logic shared by several use cases that depends on an infrastructure detail
  infrastructure/
    models/          # SQLAlchemy models
    repositories/    # interface implementations; model <-> entity mapping lives in the same module
    bot/             # aiogram, the rest-timer notification queue
    db.py
  api/
    routers/         # HTTP only: validation and delegation
    schemas/         # Pydantic request/response schemas; entity -> schema mapping lives next to them
    dependencies.py  # get_current_user and other request-scoped Depends
  core/
    config.py
    container.py
  main.py
```

- Dependency direction: `api` → `application` → `domain`; `infrastructure` implements `domain` interfaces; `engine` depends on nothing. Only `core/container.py` knows every layer.
- Fewer folders over more: a new subfolder appears only when a folder gets crowded. A module is named after what it implements, not after the nearest entity.

## Patterns

**Entities.** Domain dataclasses live only in `domain/entities/`. `NewXEntity` has no `id`; `XEntity` has a required `id: int` (never `id: int | None`). `IRepository.create()` takes `NewXEntity` and returns `XEntity`. Use `| None` only when the value can really be absent by business rules or an external contract; no optional fields or defaults for convenience.

**Exceptions.**

```python
class SomeError(Exception):

    message = "Something went wrong."

    def __init__(self) -> None:
        super().__init__(self.message)
```

Inherit directly from `Exception`, keep `message` as a class attribute, raise without a message. `__init__` may take extra parameters to carry context.

**DI.** `Container` is a plain class with lazy factory methods (an object is built only when a request needs it). FastAPI gets it with `container: Container = Depends(get_container)`; a router calls `container.x_use_case().execute(...)` and never constructs a use case or repository itself. No other DI mechanism.

**Repositories.** One repository, one data source. A repository never commits, never makes use-case decisions and never raises domain/application exceptions: it returns an entity, `None`, a list or the result of an operation. What `None` means is decided by the use case.

**Transactions.** The use case that owns a scenario commits once, at the end, through `IUnitOfWork`; use cases never see `AsyncSession`. Read-only use cases do not commit. On an exception nothing is committed and closing the request session rolls back.

**Concurrency.** Where a real race exists (a double tap on "log set", a repeated import, timer actions), use `INSERT ... ON CONFLICT DO NOTHING RETURNING` or a conditional `UPDATE ... WHERE <old state> RETURNING` instead of read-check-write, and add a test that fires the requests in parallel (`asyncio.gather`). Elsewhere this is not required. A list returned to a client orders by a unique tie-breaker last (`ORDER BY started_at, id`).

**Configuration.** Every tunable value (TTLs, limits, engine thresholds) lives in `core/config.py` and reaches a class through its constructor, wired in `container.py`. Use cases, domain services and the engine never import `settings`. Secrets have no default value; in `prod` the app refuses to start with a placeholder. A nested config used as a field default is a plain `BaseModel`, not `BaseSettings`.

**Services.** `domain/services/`: pure rules with no infrastructure. `application/services/`: logic reused by several use cases that depends on an infrastructure detail (the initData signature, the FitNotes file format). Decide first whether something is a pure rule before putting it in `application/services/`.

**Auth.** The Telegram `initData` comes in a header on every request (`docs/mvp.md`, section 16), checked by `Depends(get_current_user)` declared on each route, never by middleware. Every request checks the signature, the age of `auth_date` and the whitelist, and reads the user from the database. The `initData` TTL is long (about 24 hours, from config): Telegram does not refresh it while the app stays open, and a workout lasts hours. Compare signatures with `hmac.compare_digest` on `bytes`.

**Input.** Standard Pydantic validation is enough (users are whitelisted). Malformed `initData` ends as `401`, never `500`.

**Migrations.** Every model change ships with an Alembic revision in the same commit. Autogenerate output is a draft: review it by hand (it emits no `CREATE EXTENSION` and does not drop enum types in `downgrade()`). Every revision has a working `downgrade()`. Never edit a revision that has been applied: fix it with a new one. A new model must be exported from `infrastructure/models/__init__.py`, otherwise autogenerate skips it. Reference data (the exercise library) may be seeded in revisions. No credentials in `alembic.ini`: the URL comes from settings.

**Two histories (branch `experimental`).** The database must stay usable by `main`, so `alembic/versions/` is not touched. New revisions go to `alembic_exp/` (`x001`, `x002`, ...; own version table `alembic_version_exp`, `alembic -c alembic_exp.ini ...`) and only add: new tables, or new columns that are nullable or have a server default. Old columns, and the keys of `users.settings` and `users.profile`, only ever get values `main` knows; new per-user settings go to `users.coach`. After a new revision run `scripts/rollback_check.sh`.

**Docker.** The image runs as a non-root user; `.dockerignore` keeps `.env`, `.git`, `.venv` and tests out; settings come from the environment at run time, never baked in. Tests use a separate database configured in `.env.test`.

## Code style

- Follow the surrounding code. Clear, explicit names; focused functions and classes; no business logic in HTTP handlers or duplicated between layers.
- No abstractions, helpers or patterns without a real need. Do not split a few repeated lines into tiny helpers.
- Private helpers go above the public code that uses them, right after `__init__`.
- Comments and docstrings in English, only when they explain something non-obvious.
- Mappers are named `map_<source>_to_<target>`.
- Do not rewrite working code without a reason related to the current task.

## Tests

- Test what really matters: the engine rules (the examples in `docs/mvp.md`, section 8.2), auth, the FitNotes import, the races listed above, and every bug fix (with a test that fails on the old code). Skip trivial plumbing.
- `tests/unit`: no Postgres. Fakes implement the real ABC on the whole contract: return copies, return `None` where the real one does.
- `tests/integration`: real Postgres; the fixtures refuse a database whose name does not end in `_test_db`.
- The expected `initData` signature comes from an independent source (`openssl`), not from the code under test.
- No tests that restate the implementation.
