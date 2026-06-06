# LLM Conductor

Orchestration platform for LLM jobs. FastAPI API server, Celery workers backed by
Redis, a Streamlit HMI, and a Postgres (ParadeDB) database with Alembic migrations —
all wired together with Docker Compose.

## Tech Stack

- **Language**: Python 3.13+
- **Package manager**: [uv](https://docs.astral.sh/uv/)
- **API**: FastAPI
- **Task queue**: Celery + Redis
- **Database**: Postgres (ParadeDB image) with SQLAlchemy + Alembic
- **HMI**: Streamlit
- **Linting/formatting**: Ruff
- **Containers**: Docker Compose

## Services

| Service         | Port  | Description                          |
|-----------------|-------|--------------------------------------|
| `api`           | 8000  | FastAPI server (`GET /health`)       |
| `hmi`           | 8501  | Streamlit dashboard                  |
| `postgres`      | 5432  | ParadeDB / Postgres 17               |
| `redis`         | 6379  | Celery broker + result backend       |
| `celery-worker` | —     | Async task processing                |
| `celery-beat`   | —     | Periodic task scheduler              |
| `flower`        | 5555  | Celery monitoring dashboard          |

## Quick start

Tasks are run with [taskipy](https://github.com/taskipy/taskipy) via `uv run task <name>`
(cross-platform — no `make` required).

```bash
# 1. Install dependencies (bootstrap — installs taskipy itself too)
uv sync

# 2. Bring up the dev stack (hot reload via bind-mounted source)
uv run task up-build         # docker compose up -d --build (base + dev override)

# 3. Apply database migrations
uv run task db-upgrade       # alembic upgrade head

# 4. Check health
curl http://localhost:8000/health
```

Open the HMI at <http://localhost:8501> and the API docs at <http://localhost:8000/docs>.

### Dev vs. production

`compose.yaml` is the production-leaning base; `compose.override.yaml` (auto-merged by
`docker compose up`) adds dev conveniences — bind-mounted source, `fastapi dev` auto-reload,
and colored logs. For a production-style run (slim image, `fastapi run`, no bind mounts):

```bash
uv run task up-prod          # docker compose -f compose.yaml up -d --build
```

> **Secrets:** the DB credentials default to insecure dev values (`admin`/`password`).
> Compose reads `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` (and builds
> `DATABASE_URL` from them) from your environment or a `.env` file — set strong values
> there for any real deployment (ideally via a secrets manager / Docker secrets). See
> `.env.example`.

## Development

```bash
uv run task lint       # ruff check
uv run task typecheck  # ty check
uv run task fix        # ruff check --fix + ruff format
uv run task test       # full pytest suite
uv run task test-cov   # tests + coverage report (must stay >= 90%)
uv run task check      # one-shot: lint + format check + type check + tests+coverage (CI mirror)
uv run task down       # tear everything down

# create a migration (message is appended)
uv run task db-migrate "add jobs table"
```

Run `uv run task --list` for the full command list.

### Git hooks & CI

Install the pre-commit hooks once (`uv run task hooks`); thereafter ruff, ruff-format and
ty run on every commit. CI (GitHub Actions) runs the same lint/type/test checks plus a
Docker image build on every push and pull request.

## Layout

```
src/
├── api/          FastAPI app (main.py) + Celery app (worker.py)
├── core/         Settings / configuration
├── db/           SQLAlchemy models, session, Alembic migrations
└── hmi/          Streamlit dashboard
tests/
├── unit/         Fast, isolated tests
├── functional/   API behaviour via TestClient
├── integration/  Tests against real services (Postgres/Redis)
└── performance/  Latency / throughput checks
```

## License

LLM Conductor is **dual-licensed**:

- **Open source:** [GNU AGPL-3.0-or-later](./LICENSE) — free to use, modify, and
  self-host; network-deployed modifications must share their source.
- **Commercial:** a separate license is available for proprietary/closed-source or
  hosted use without AGPL obligations.

See [`LICENSING.md`](./LICENSING.md) for details (including the contributor CLA
requirement) and commercial-licensing contact.
