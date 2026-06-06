"""Application configuration loaded from the environment.

Settings are read from environment variables (and a local `.env` file when present).
Defaults point at the services exposed on `localhost` by `compose.yaml` so the app
runs out of the box for local development.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for LLM Conductor.

    Attributes:
        database_url: SQLAlchemy connection string (async psycopg3 driver).
        db_pool_size: Number of persistent connections kept in the pool.
        db_max_overflow: Extra connections allowed beyond `db_pool_size` under load.
        db_pool_recycle: Seconds before a pooled connection is recycled (avoids stale
            connections being closed by the server/proxy).
        celery_broker_url: Redis URL used as the Celery broker.
        celery_result_backend: Redis URL used to store Celery results.
        api_base_url: Base URL the HMI uses to reach the API.
        log_level: Root logging level (e.g. `DEBUG`, `INFO`, `WARNING`).
        log_format: Log output format: `console` (human-friendly text) or `json`
            (one structured JSON object per line, for production).
        log_color: Whether to colorize `console` output: `auto` (color when attached to a
            terminal), `always` (force color), or `never` (plain text). Ignored for `json`.
    """

    database_url: str = "postgresql+psycopg://admin:password@localhost:5432/llm_conductor"
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_recycle: int = 1800
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    api_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"
    log_format: str = "console"
    log_color: str = "auto"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
