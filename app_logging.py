"""JSON application logs correlated with the HTTP response."""

import logging
import re
from collections.abc import Awaitable, Callable
from logging.handlers import RotatingFileHandler
from uuid import uuid4

import structlog
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from structlog.typing import EventDict, Processor

from config import get_settings

REQUEST_ID_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")


def json_renderer(log_file: str | None) -> Processor:
    renderer = structlog.processors.JSONRenderer(ensure_ascii=False)
    if log_file is None:
        return renderer

    # Keep the archive handler isolated from the process-wide logging settings.
    archive = logging.Logger("todo.request_archive")  # noqa: LOG001
    archive.addHandler(
        RotatingFileHandler(
            log_file, maxBytes=10 * 1024 * 1024, backupCount=4, encoding="utf-8"
        )
    )

    def render_and_archive(
        logger: object, method_name: str, event_dict: EventDict
    ) -> str | bytes:
        message = renderer(logger, method_name, event_dict)
        archive.info("%s", message)
        return message

    return render_and_archive


settings = get_settings()
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        json_renderer(settings.log_file),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(
        logging.getLevelNamesMapping()[settings.log_level]
    ),
)
log = structlog.get_logger()


async def request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    incoming = request.headers.get("X-Request-ID", "")
    request_id = incoming if REQUEST_ID_RE.fullmatch(incoming) else uuid4().hex
    structlog.contextvars.clear_contextvars()
    with structlog.contextvars.bound_contextvars(
        request_id=request_id, method=request.method, path=request.url.path
    ):
        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001 - keep the request ID on server errors
            log.error("request failed", error_type=type(exc).__name__)
            response = JSONResponse(
                status_code=500, content={"detail": "Internal Server Error"}
            )
        response.headers["X-Request-ID"] = request_id
        log.info("request finished", status=response.status_code)
        return response
