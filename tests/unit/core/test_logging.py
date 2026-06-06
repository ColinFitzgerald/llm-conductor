"""Unit tests for src/core/logging.py."""

import io
import json
import logging
import sys

from src.core.logging import ColorFormatter, JsonFormatter, _should_color


class _TTYStringIO(io.StringIO):
    """A StringIO that reports itself as an interactive terminal."""

    def isatty(self) -> bool:
        return True


def _record(level: int = logging.INFO, msg: str = "hello") -> logging.LogRecord:
    return logging.LogRecord("test", level, __file__, 1, msg, None, None)


def test_color_formatter_adds_ansi_when_enabled() -> None:
    formatter = ColorFormatter(use_color=True)
    output = formatter.format(_record(logging.ERROR))
    assert "\033[31m" in output  # red for ERROR
    assert "\033[0m" in output  # reset
    assert "ERROR" in output


def test_color_formatter_plain_when_disabled() -> None:
    formatter = ColorFormatter(use_color=False)
    output = formatter.format(_record(logging.ERROR))
    assert "\033[" not in output
    assert "ERROR" in output


def test_color_formatter_does_not_mutate_record() -> None:
    record = _record(logging.WARNING)
    ColorFormatter(use_color=True).format(record)
    assert record.levelname == "WARNING"


def test_should_color_modes() -> None:
    tty = _TTYStringIO()
    non_tty = io.StringIO()  # isatty() is False

    assert _should_color("always", non_tty) is True
    assert _should_color("never", tty) is False
    assert _should_color("auto", tty) is True
    assert _should_color("auto", non_tty) is False


def test_should_color_auto_respects_no_color(monkeypatch) -> None:
    tty = _TTYStringIO()
    monkeypatch.setenv("NO_COLOR", "1")
    assert _should_color("auto", tty) is False


def test_json_formatter_outputs_valid_json() -> None:
    data = json.loads(JsonFormatter().format(_record(logging.INFO, "hello")))
    assert data["level"] == "INFO"
    assert data["logger"] == "test"
    assert data["message"] == "hello"
    assert "timestamp" in data


def test_json_formatter_includes_extra_fields() -> None:
    record = _record(logging.INFO, "job done")
    record.job_id = "abc123"  # what logging does for `extra={"job_id": "abc123"}`
    data = json.loads(JsonFormatter().format(record))
    assert data["job_id"] == "abc123"


def test_json_formatter_serializes_exception() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.LogRecord(
            "test", logging.ERROR, __file__, 1, "failed", None, sys.exc_info()
        )
    data = json.loads(JsonFormatter().format(record))
    assert "ValueError" in data["exception"]


def test_configure_logging_selects_json_formatter(monkeypatch) -> None:
    from src.core import logging as core_logging
    from src.core.config import settings

    monkeypatch.setattr(settings, "log_format", "json")
    core_logging.configure_logging(force=True)
    try:
        handler = logging.getLogger().handlers[0]
        assert isinstance(handler.formatter, JsonFormatter)
    finally:
        # Restore the default console config for any later tests.
        monkeypatch.setattr(settings, "log_format", "console")
        core_logging.configure_logging(force=True)
