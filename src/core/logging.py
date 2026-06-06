"""Centralized logging configuration.

Use `get_logger()` everywhere instead of calling `logging` directly. The first
call configures the root logger (level driven by `settings.log_level`); subsequent
calls are cheap and idempotent.

Output format is chosen by `settings.log_format` (env var `LOG_FORMAT`):

* `console` (default) — human-friendly single-line text, colorized per `settings.log_color`
  (env var `LOG_COLOR`: `auto` (default) / `always` / `never`; `auto` colorizes only on a
  TTY and honors `NO_COLOR`, see https://no-color.org).
* `json` — one JSON object per line (structured logs for production / log aggregators).

Example:
    from src.core.logging import get_logger

    logger = get_logger(__name__)
    logger.info("service started")
    logger.info("job finished", extra={"job_id": "abc123"})  # extra fields appear in JSON
"""

import contextlib
import datetime as dt
import json
import logging
import os
import sys
from typing import TextIO

_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Standard LogRecord attribute names — anything else on a record is a user-supplied
# `extra=` field that the JSON formatter should include.
_RESERVED_LOG_RECORD_ATTRS = frozenset(vars(logging.makeLogRecord({})))

_RESET = "\033[0m"
_LEVEL_COLORS: dict[int, str] = {
    logging.DEBUG: "\033[36m",  # cyan
    logging.INFO: "\033[32m",  # green
    logging.WARNING: "\033[33m",  # yellow
    logging.ERROR: "\033[31m",  # red
    logging.CRITICAL: "\033[1;31m",  # bold red
}

_configured = False


class ColorFormatter(logging.Formatter):
    """Logging formatter that colorizes the level name by severity.

    Attributes:
        use_color: When `True`, wrap the record's level name in ANSI color codes.
    """

    def __init__(
        self,
        fmt: str = _LOG_FORMAT,
        datefmt: str = _DATE_FORMAT,
        *,
        use_color: bool = True,
    ) -> None:
        """Initialize the formatter.

        Args:
            fmt: `%`-style format string.
            datefmt: `strftime` format for the `asctime` field.
            use_color: Whether to apply ANSI colors to the level name.
        """
        super().__init__(fmt=fmt, datefmt=datefmt)
        self.use_color = use_color

    def format(self, record: logging.LogRecord) -> str:
        """Format a record, coloring its level name when enabled.

        Args:
            record: The log record to format.

        Returns:
            The formatted (and optionally colorized) log line.
        """
        if not self.use_color:
            return super().format(record)

        color = _LEVEL_COLORS.get(record.levelno, "")
        original_levelname = record.levelname
        if color:
            record.levelname = f"{color}{original_levelname}{_RESET}"
        try:
            return super().format(record)
        finally:
            record.levelname = original_levelname


class JsonFormatter(logging.Formatter):
    """Formatter that emits one JSON object per log record (structured logging).

    Includes the standard fields plus any `extra=` fields attached to the record, and
    serializes exception/stack info when present.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Render the record as a single-line JSON object.

        Args:
            record: The log record to format.

        Returns:
            A JSON string (no trailing newline).
        """
        payload: dict[str, object] = {
            "timestamp": dt.datetime.fromtimestamp(record.created, tz=dt.UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Include user-supplied `extra=` fields (anything not on a standard LogRecord).
        for key, value in record.__dict__.items():
            if key not in _RESERVED_LOG_RECORD_ATTRS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)
        return json.dumps(payload, default=str)


def _enable_windows_ansi() -> None:
    """Best-effort enable of ANSI escape processing on legacy Windows consoles."""
    if os.name != "nt":
        return
    # Coloring is best-effort — suppress any failure enabling VT processing.
    with contextlib.suppress(Exception):  # pragma: no cover - Windows console only
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        enable_vt_processing = 0x0004
        for std_handle_id in (-11, -12):  # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
            handle = kernel32.GetStdHandle(std_handle_id)
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | enable_vt_processing)


def _should_color(mode: str, stream: TextIO) -> bool:
    """Decide whether to colorize output for the given mode and stream.

    Args:
        mode: One of `auto`, `always` or `never` (case-insensitive).
        stream: The stream logs will be written to.

    Returns:
        `True` if output should be colorized.
    """
    normalized = mode.strip().lower()
    if normalized == "always":
        return True
    if normalized == "never":
        return False
    # auto
    if os.environ.get("NO_COLOR"):
        return False
    return bool(getattr(stream, "isatty", None) and stream.isatty())


def configure_logging(level: str | int | None = None, *, force: bool = False) -> None:
    """Configure the root logger once for the whole application.

    Safe to call multiple times; configuration is applied only on the first call
    unless `force` is set.

    Args:
        level: Logging level as a name or numeric value. Defaults to
            `settings.log_level`.
        force: Reconfigure even if logging was already configured.
    """
    # Imported lazily so importing this module never triggers settings validation
    # at import time (and to avoid any import cycles).
    from src.core.config import settings

    global _configured
    if _configured and not force:
        return

    stream: TextIO = sys.stderr
    formatter: logging.Formatter
    if settings.log_format.strip().lower() == "json":
        formatter = JsonFormatter()
    else:
        use_color = _should_color(settings.log_color, stream)
        if use_color:
            _enable_windows_ansi()
        formatter = ColorFormatter(use_color=use_color)

    handler = logging.StreamHandler(stream)
    handler.setFormatter(formatter)

    logging.basicConfig(
        level=level if level is not None else settings.log_level,
        handlers=[handler],
        force=force,
    )
    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger for the given name.

    Args:
        name: Logger name, conventionally `__name__` of the calling module.

    Returns:
        A `logging.Logger` ready for use.
    """
    configure_logging()
    return logging.getLogger(name)
