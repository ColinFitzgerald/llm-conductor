#######################################################################################################################
# Builder — resolve and install dependencies (with the build toolchain) into /app/.venv.
#######################################################################################################################
FROM python:3.13-slim AS builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        python3-dev \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# uv from its pinned official image (reproducible; no network install script).
COPY --from=ghcr.io/astral-sh/uv:0.9.5 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# Install only third-party dependencies from the committed lockfile (no dev deps, and the
# project itself is not installed — its source is added to the runtime image directly).
COPY pyproject.toml uv.lock /app/
RUN uv sync --locked --no-dev --no-install-project

#######################################################################################################################
# Runtime — slim image with only the runtime library, the prebuilt venv, and the source.
#
# Shared by the api, celery-worker, celery-beat, flower and hmi services; each service's
# command is supplied by compose. Runs as an unprivileged user.
#######################################################################################################################
FROM python:3.13-slim AS runtime

# libpq5 is the runtime library psycopg links against — no compilers/headers in this stage.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Unprivileged runtime user.
RUN useradd --create-home --uid 1000 app

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY ./src /app/src

USER app

EXPOSE 8000

# Default command (the API); compose overrides it for the worker/beat/flower/hmi services.
CMD ["fastapi", "run", "src/api/main.py", "--host", "0.0.0.0"]
