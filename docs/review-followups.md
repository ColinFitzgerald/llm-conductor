# Project review — follow-up checklist

Working list from the 2026-06-05 project review. Check items off as we address them.
(This is a scratch/working doc — keep or delete it at the final commit.)

## 🔴 High priority

- [ ] **1. Commit the work to git** — only `LICENSE` + `README.md` are tracked; everything
  else is untracked and `uv.lock` is not tracked. _Deferred: do this LAST, after the other
  items are addressed._
- [x] **2. Confirm the license** — DECIDED: AGPL-3.0 + commercial dual license. Added
  `license = "AGPL-3.0-or-later"` + authors to `pyproject.toml`, `LICENSING.md`, and a
  README License section. _Follow-up: formalize a CLA (item 18) before accepting external
  contributions._
- [~] **18. Formalize a CLA** — `CONTRIBUTING.md` guard added (no external PRs merged until a
  CLA exists; reinforces `LICENSING.md`). Still TODO: create the GitHub tracking issue
  (command/body provided — needs `gh` installed or web UI) and set up the actual CLA
  mechanism before accepting any third-party contribution. Safe to defer while solo.
- [x] **3. Dockerfile lockfile fix** — DONE: now `COPY pyproject.toml uv.lock` + `uv sync
  --locked --no-dev` (dropped the redundant `uv lock`), and uv installed from the pinned
  official image (`ghcr.io/astral-sh/uv:0.9.5`) instead of `curl | sh`. Not yet validated
  with an actual image build.
- [x] **4. Type checker** — DONE: added **ty** (Astral, Node-free) as a dev dep with a
  `typecheck` task and `[tool.ty]` config (python 3.13, include src/tests). Fixed a test
  to be type-clean; `uv run task typecheck` passes. _ty is pre-1.0 — swap to mypy is a
  ~5-min change if needed. Add to CI under item 9._

## 🟡 Medium priority

- [x] **5. Unused dependencies** — DONE: added a `flower` service (port 5555,
  container `llm-conductor-celery-flower`); `testcontainers` is now used by the
  integration fixture. Neither dependency is dead anymore.
- [x] **6. Integration tests now run for real** — DONE: `tests/integration/conftest.py`
  boots an ephemeral ParadeDB via testcontainers + runs migrations + repoints the app
  engine; integration tests pass against it (skip only if Docker is unavailable). Found &
  fixed a Windows ProactorEventLoop/psycopg issue via a `SelectorEventLoop` loop-factory
  hook. _Still add these to CI under item 9._
- [x] **7. Dev/prod container story** — DONE: multi-stage `Dockerfile` (builder compiles
  deps with toolchain → slim `runtime` stage with only `libpq5`, non-root `app` user,
  `fastapi run` default CMD). `compose.yaml` is the prod-leaning base (no bind mounts,
  `fastapi run`, api `/health/live` healthcheck, no forced log color); `compose.override.yaml`
  auto-merges dev conveniences (bind mounts, `fastapi dev`, `LOG_COLOR=always`). Added
  `task up-prod`. Both configs validated via `docker compose config`. _Image build itself
  not yet run (per the hold-off on builds)._
- [x] **8. Logging unified + structured option** — DONE: `LOG_FORMAT=console|json` toggle
  (console = colored `ColorFormatter` for dev; json = `JsonFormatter`, one structured
  object/line with `extra=` fields + exceptions, for prod). Celery routed through our config
  via `worker_hijack_root_logger=False`. Prod compose sets `LOG_FORMAT=json`, dev override
  `console`. uvicorn access logs left in uvicorn's format (intentional simple scope — can
  revisit with structlog later if richer context is wanted).
- [x] **9. CI + pre-commit** — DONE: `.github/workflows/ci.yml` (quality job: ruff,
  `ruff format --check`, ty, pytest with Docker for integration tests; plus a docker-build
  job for the runtime image). `.pre-commit-config.yaml` (ruff + ruff-format + ty + file
  hygiene). Added `pre-commit` dev dep and `check` / `hooks` / `pre-commit` tasks. Configs
  validated locally; the workflow first runs once the repo is pushed (item 1).
- [x] **10. compose coupling** — DONE: `celery-worker` now `depends_on` postgres (healthy)
  + redis instead of `api`.

- [x] **19. Test coverage** — DONE: added `pytest-cov` + `[tool.coverage.*]` config
  (`source=src`, migrations omitted), a `test-cov` task, and a **`fail_under=90`** gate wired
  into CI and `task check`. Wrote tests to close real gaps (/tasks endpoints, `get_database_ok`
  both branches, db_session rollback, JSON logging branch, HMI `main()` branches); coverage
  75% → **~96%**. Windows-only ANSI block marked `# pragma: no cover`.

## 🟢 Low priority / polish

- [ ] **11. Request-scoped DB dependency** — add `get_db()` FastAPI dependency when DB
  routes arrive; note `db_session` commits even on read-only blocks. _(left for when DB
  routes exist.)_
- [x] **12. Liveness vs readiness** — DONE: added `GET /health/live` (no deps); `/health`
  stays the DB-backed readiness probe.
- [x] **13. `.python-version`** — DONE: added (`3.13`).
- [x] **14. ruff rule sets** — DONE: added `SIM`, `C4`, `PIE`, `RUF`, `ASYNC` (deferred
  `S`/security — would need per-file ignores for test asserts; revisit later). Fixed the
  findings it surfaced (stale noqas → `contextlib.suppress`, removed bogus `# noqa: F401`).
- [x] **15. Secrets** — DONE: compose no longer hard-codes the DB password — it reads
  `POSTGRES_USER`/`POSTGRES_PASSWORD`/`POSTGRES_DB` (env/.env, dev defaults via `${VAR:-...}`)
  and single-sources them into `DATABASE_URL`. Documented prod override requirement in
  `.env.example` (⚠️ warning), README, and CLAUDE.md. `Settings` defaults remain localhost
  dev fallbacks. _Note: `${:-}` still allows a forgotten prod override to fall back to dev
  creds; a secrets manager / Docker secrets is the enforced step if wanted later._
- [x] **16. HMI smoke test** — DONE: `tests/unit/hmi/test_main.py` (import + callable check).
- [~] **17. Pinned `container_name`s** — INTENTIONALLY KEPT: user prefers explicit, grouped
  container names (e.g. `llm-conductor-celery-flower`). Revisit only if scaling/parallel
  copies are needed.
