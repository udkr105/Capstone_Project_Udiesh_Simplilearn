import re
import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware


_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        structlog.contextvars.clear_contextvars()
        supplied_id = request.headers.get("X-Request-ID")
        request_id = (
            supplied_id
            if supplied_id and _SAFE_REQUEST_ID.fullmatch(supplied_id)
            else uuid.uuid4().hex
        )
        structlog.contextvars.bind_contextvars(request_id=request_id)

        started = time.perf_counter()
        logger = structlog.get_logger("netpulse.request")

        try:
            response = await call_next(request)
            path_template = request.url.path
            route = request.scope.get("route")
            if route is not None:
                path_template = getattr(route, "path", path_template)

            logger.info(
                "request_completed",
                method=request.method,
                path=path_template,
                status_code=response.status_code,
                duration_ms=round((time.perf_counter() - started) * 1000, 3),
            )
            response.headers["X-Request-ID"] = request_id
            return response
        except Exception as exc:
            logger.exception(
                "unexpected_exception",
                exception_type=type(exc).__name__,
            )
            raise
        finally:
            structlog.contextvars.clear_contextvars()
