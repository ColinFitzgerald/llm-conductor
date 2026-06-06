"""Unit tests for src/core/config.py."""

from src.core.config import Settings


def test_settings_defaults() -> None:
    settings = Settings()
    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.celery_broker_url.startswith("redis://")
    assert settings.celery_result_backend.startswith("redis://")


def test_settings_env_override(monkeypatch) -> None:
    monkeypatch.setenv("CELERY_BROKER_URL", "redis://example:6379/1")
    settings = Settings()
    assert settings.celery_broker_url == "redis://example:6379/1"
