"""HTTP request logging middleware and frontend log ingest."""

from __future__ import annotations

import time
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from src.shared.logging_setup import get_logger

http_logger = get_logger("http")
frontend_logger = get_logger("frontend")

# Paths that should not spam HTTP access logs.
_SKIP_HTTP_LOG_PATHS = {"/health"}


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.url.path in _SKIP_HTTP_LOG_PATHS:
            return await call_next(request)

        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            elapsed_ms = (time.perf_counter() - started) * 1000
            http_logger.exception(
                "http_error method=%s path=%s duration_ms=%.1f",
                request.method,
                request.url.path,
                elapsed_ms,
            )
            raise

        elapsed_ms = (time.perf_counter() - started) * 1000
        status = response.status_code
        msg = (
            f"http_request method={request.method} path={request.url.path} "
            f"status={status} duration_ms={elapsed_ms:.1f}"
        )
        if status >= 500:
            http_logger.error(msg)
        elif status >= 400:
            http_logger.warning(msg)
        else:
            http_logger.info(msg)
        return response


class ClientLogIn(BaseModel):
    level: Literal["INFO", "WARN", "ERROR"] = "INFO"
    message: str = Field(min_length=1, max_length=4000)
    context: dict | None = None


router = APIRouter(tags=["logging"])


@router.post("/client-logs", status_code=204)
def ingest_client_log(payload: ClientLogIn) -> None:
    """Accept browser/UI logs so they land in the same stdout + file as API."""
    ctx = ""
    if payload.context:
        # Keep one line; avoid dumping huge payloads.
        parts = [f"{k}={v}" for k, v in list(payload.context.items())[:20]]
        ctx = " " + " ".join(parts)

    line = f"frontend {payload.message}{ctx}"
    if payload.level == "ERROR":
        frontend_logger.error(line)
    elif payload.level == "WARN":
        frontend_logger.warning(line)
    else:
        frontend_logger.info(line)
