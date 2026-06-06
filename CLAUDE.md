# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project Overview

LLM Conductor is an orchestration platform for LLM jobs. It is composed of a FastAPI
API server, Celery workers backed by Redis, a Streamlit HMI, and a Postgres (ParadeDB)
database managed with SQLAlchemy + Alembic. Everything runs under Docker Compose.

## Tech Stack

- **Language**: Python 3.13+
- **Package manager**: uv (use `uv sync` / `uv run ...`, never bare `pip`)
- **API**: FastAPI
- **Task queue**: Celery + Redis
- **Database**: Postgres (`paradedb/paradedb:latest-pg17`), SQLAlchemy 2.x, Alembic
- **HMI**: Streamlit
- **Linting/formatting**: Ruff
- **Type checking**: ty (Astral; pre-1.0, config in `[tool.ty]`)
- **Task runner**: taskipy (`uv run task <name>`; tasks in `pyproject.toml`)
- **Containers**: Docker Compose; multi-stage `Dockerfile` (builder → slim runtime, non-root)
  shared by all Python services. `compose.yaml` is the prod-leaning base; `compose.override.yaml`
  adds dev conveniences (auto-merged by `docker compose up`).

## Directory Structure

```
src/
├── api/
│   ├── main.py            # FastAPI: /health/live, /health (+DB), /tasks/ping, /tasks/{id}
│   └── worker.py          # Celery app + tasks (ping)
├── core/
│   ├── config.py          # Pydantic-settings Settings + singleton `settings`
│   └── logging.py         # get_logger() — shared, centrally configured logging
├── db/
│   ├── base.py            # SQLAlchemy DeclarativeBase
│   ├── models.py          # ORM models (none yet)
│   ├── session.py         # async engine + pool + db_session() context manager
│   └── migrations/        # Alembic environment + versions/
└── hmi/
    └── main.py            # Streamlit dashboard
tests/                     # each category mirrors the src/ tree (see rule below)
├── unit/                  # Fast, no external services
│   ├── api/test_worker.py
│   ├── core/test_config.py, test_logging.py
│   └── hmi/test_main.py
├── functional/            # API via FastAPI TestClient
│   └── api/test_main.py
├── integration/           # Real Postgres/Redis (auto-skip when unavailable)
│   └── db/test_session.py
└── performance/           # Latency/throughput budgets
    └── api/test_main.py
```

## Conventions

- **Imports are absolute from the `src` package** (e.g. `from src.core.config import settings`).
  The repo root is on `sys.path` (via `PYTHONPATH=/app` in containers, `pythonpath = ["."]`
  for pytest). There is intentionally no `__init__.py` at the repo root.
- **Type hints everywhere.** Use modern syntax (`str | None`, `list[...]`).
- **Docstrings** follow the Google Python Style Guide (summary line, then
  `Args:`/`Returns:`/`Raises:`/`Yields:` as applicable).
- Configuration is read once into the `settings` singleton in `src/core/config.py`;
  add new settings there rather than calling `os.environ` directly.
- **Logging**: always use `from src.core.logging import get_logger` →
  `logger = get_logger(__name__)`. Never call `logging.basicConfig` in app modules;
  `get_logger` configures the root logger once (level from `settings.log_level`).
  `LOG_FORMAT` selects the formatter: `console` (default, colorized via `ColorFormatter`;
  `LOG_COLOR` = `auto`/`always`/`never`) or `json` (`JsonFormatter`, one structured object
  per line — used in prod). Pass structured fields with `logger.info("msg", extra={...})`.
  Celery logs flow through this config (`worker_hijack_root_logger=False`); uvicorn keeps
  its own access-log format (intentionally left simple).

## Common Commands

Tasks are defined with **taskipy** in `pyproject.toml` (`[tool.taskipy.tasks]`) and run
cross-platform via `uv run task <name>` — there is no Makefile.

```bash
uv sync                          # install deps (bootstrap; also installs taskipy)
uv run task up-build             # DEV: build + start all containers (base + override)
uv run task up / down            # start / stop+remove the dev stack
uv run task up-prod              # PROD: docker compose -f compose.yaml up -d --build
uv run task db-upgrade           # alembic upgrade head
uv run task db-migrate "msg"     # alembic revision --autogenerate -m "msg"
uv run task db-downgrade         # alembic downgrade -1
uv run task lint                 # ruff check
uv run task fix                  # ruff check --fix + ruff format
uv run task typecheck            # ty check (static type checking)
uv run task test                 # full pytest suite
uv run task test-unit | test-functional | test-integration | test-performance
uv run task test-cov             # tests with coverage report (gate: fail_under=90)
uv run task check                # one-shot local CI mirror: lint+format-check+ty+tests+cov
uv run task hooks                # install git pre-commit hooks (once)
uv run task pre-commit           # run pre-commit on all files
```

Run `uv run task --list` for the full list. To add a command, add an entry under
`[tool.taskipy.tasks]` in `pyproject.toml`.

## Docker Services

| Service         | Port | Command (prod / dev)                                       |
|-----------------|------|------------------------------------------------------------|
| `api`           | 8000 | `fastapi run` (prod) / `fastapi dev` (dev) — has healthcheck |
| `hmi`           | 8501 | `streamlit run src/hmi/main.py`                            |
| `postgres`      | 5432 | ParadeDB (db `llm_conductor`, user/pass `admin`)           |
| `redis`         | 6379 | broker + result backend                                    |
| `celery-worker` | —    | `celery -A src.api.worker.celery worker`                   |
| `celery-beat`   | —    | `celery -A src.api.worker.celery beat`                     |
| `flower`        | 5555 | `celery -A src.api.worker.celery flower` (monitor)         |

**Dev vs prod:** `compose.yaml` (base) is production-leaning — no bind mounts, `fastapi run`,
an `api` healthcheck on `/health/live`, no forced log color. `compose.override.yaml` is
auto-merged by `docker compose up` (i.e. `task up`) and adds dev conveniences: bind-mount
`./src`, `fastapi dev` (reload), `LOG_COLOR=always`. For a prod-style run use `task up-prod`
(`-f compose.yaml`, no override). The shared image is built from the multi-stage `Dockerfile`
(`runtime` target) and reused by every Python service.

## Database / Migrations

- **All DB access is async.** Use the `db_session` async context manager from
  `src/db/session.py` (`async with db_session() as session: ...`); it commits on a clean
  exit, rolls back on error, and returns the connection to the pool. The async engine
  uses the `psycopg` (v3) driver and a connection pool sized via the `DB_POOL_SIZE` /
  `DB_MAX_OVERFLOW` / `DB_POOL_RECYCLE` settings. Alembic still runs synchronously with
  the same driver/URL.
- ORM models live in `src/db/models.py` and inherit `Base` from `src/db/base.py`.
- Alembic config: `alembic.ini` (script_location → `src/db/migrations`). The DB URL and
  `target_metadata` are wired from `src.core.config` in `src/db/migrations/env.py`, so
  `alembic.ini` deliberately leaves `sqlalchemy.url` blank.
- Initial migration `0001_initial` is an intentional no-op base revision.
- After changing models: `uv run task db-migrate "describe change"` then `uv run task db-upgrade`.

## Configuration / Environment

Copy `.env.example` to `.env`. Key variables: `DATABASE_URL` (async psycopg3 driver,
`postgresql+psycopg://…`), `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` / `DB_POOL_RECYCLE`,
`CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `API_BASE_URL`, `LOG_*`.
Defaults target `localhost` so tools run without Docker; compose overrides them with
in-network hostnames (`postgres`, `redis`, `api`).

**Secrets:** compose does not hard-code the DB password — it reads `POSTGRES_USER` /
`POSTGRES_PASSWORD` / `POSTGRES_DB` (env or `.env`) and builds `DATABASE_URL` from them,
defaulting to insecure dev values (`admin`/`password`). Production must override these
(env / `.env` / secrets manager / Docker secrets) — never deploy with the defaults. The
`Settings` defaults in `config.py` are localhost dev fallbacks only.

## Testing Notes

- **RULE — test layout mirrors `src/`.** Inside each test category
  (`unit/`, `functional/`, `integration/`, `performance/`), recreate the same package
  path as the code under test and name the file after its source file. A module at
  `src/<pkg>/<name>.py` is tested by `tests/<category>/<pkg>/test_<name>.py`
  (e.g. `src/api/main.py` → `tests/functional/api/test_main.py`). Every test directory
  is a package (`__init__.py`), which keeps identically named files such as two
  `test_main.py` collision-free. When adding a new source file, create its matching
  test file(s) in the relevant category folder(s).
- `tests/conftest.py` exposes a `client` fixture (FastAPI `TestClient`) and a
  `pytest_asyncio_loop_factories` hook forcing a `SelectorEventLoop` (psycopg's async mode
  rejects Windows' default ProactorEventLoop).
- Integration tests are marked `@pytest.mark.integration`. `tests/integration/conftest.py`
  starts an **ephemeral ParadeDB container via testcontainers** (same image as production),
  applies Alembic migrations, and repoints the app engine/session factory at it. They
  **require Docker**, and **skip automatically** when Docker/testcontainers is unavailable —
  so `uv run task test` stays green offline.
- Performance tests are marked `@pytest.mark.performance` with a latency budget.
- **Coverage**: `pytest-cov` (config in `[tool.coverage.*]`, `source = src`, migrations
  omitted). Enforced at **`fail_under = 90`** — chosen to hold even when integration tests
  skip without Docker (~93%); with Docker it's ~96%. Run `uv run task test-cov`.
- **CI** (`.github/workflows/ci.yml`) runs ruff, `ruff format --check`, ty and the full
  pytest suite **with the coverage gate** on push/PR; the Ubuntu runner has Docker, so the
  integration tests run for real. A second job builds the Docker `runtime` image.
  `uv run task check` mirrors all of this locally.

## Key Files

- `pyproject.toml` — dependencies (uv), ruff/ty/pytest config, taskipy tasks
- `compose.yaml` — base (prod-leaning) service definitions
- `compose.override.yaml` — dev overrides (auto-merged by `docker compose up`)
- `Dockerfile` — multi-stage build → slim non-root `runtime` image
- `.github/workflows/ci.yml` — CI: ruff + ruff-format-check + ty + pytest, and a Docker build
- `.pre-commit-config.yaml` — ruff/ruff-format/ty + file-hygiene hooks
- `src/api/main.py` — API entry point
- `src/db/migrations/env.py` — Alembic wiring
