"""Request ids, JSON logs and Celery task logs.

The gunicorn master loads this before Django is set up, so nothing here may need settings.
"""

import json
import logging
import time
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from celery.signals import before_task_publish, task_postrun, task_prerun

request_id_var: ContextVar[str] = ContextVar("request_id", default="")

_REQUEST_ID_HEADER = "x_request_id"
_STANDARD_FIELDS = frozenset(vars(logging.makeLogRecord({}))) | {"message", "asctime", "taskName"}

task_logger = logging.getLogger("marketplace.task")


class JsonFormatter(logging.Formatter):
    """One JSON object per line, with the request id and whatever was passed as `extra`."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if request_id := request_id_var.get():
            entry["request_id"] = request_id
        for key, value in vars(record).items():
            if key not in _STANDARD_FIELDS and key != "request":
                entry[key] = value
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str, ensure_ascii=False)


def json_logging_config(level: str = "INFO") -> dict[str, Any]:
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"json": {"()": JsonFormatter}},
        "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "json"}},
        "root": {"handlers": ["console"], "level": level},
        "loggers": {
            # These come with handlers of their own, which would print each line twice
            name: {"handlers": [], "level": level, "propagate": True}
            for name in ("django", "django.server", "gunicorn.error")
        },
    }


# A task carries the id of the request that queued it, so both show up in one log search


@before_task_publish.connect
def _send_request_id(headers: dict[str, Any] | None = None, **_: Any) -> None:
    if headers is not None and (request_id := request_id_var.get()):
        headers.setdefault(_REQUEST_ID_HEADER, request_id)


@task_prerun.connect
def _start_task(task: Any = None, task_id: str = "", **_: Any) -> None:
    task.request.started_at = time.perf_counter()
    if not task.request.is_eager:
        request_id_var.set(getattr(task.request, _REQUEST_ID_HEADER, None) or task_id)


@task_postrun.connect
def _finish_task(task: Any = None, task_id: str = "", state: str = "", **_: Any) -> None:
    if task.request.is_eager:
        return
    started_at = getattr(task.request, "started_at", None)
    duration_ms = round((time.perf_counter() - started_at) * 1000, 1) if started_at else None
    task_logger.info(
        "task finished",
        extra={
            "task": task.name,
            "task_id": task_id,
            "state": state,
            "duration_ms": duration_ms,
        },
    )
    request_id_var.set("")
