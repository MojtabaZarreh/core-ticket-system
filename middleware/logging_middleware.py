import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from core.logger import logger


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception as exc:
            logger.error("[%s] Unhandled request error: %s", request_id, type(exc).__name__)
            response = JSONResponse({"detail": "Internal server error"}, status_code=500)

        route = getattr(request.scope.get("route"), "path", "unmatched")
        logger.info(
            "[%s] %s %s | %s | %.2f ms",
            request_id, request.method, route, response.status_code,
            (time.perf_counter() - started) * 1000,
        )
        response.headers["X-Request-ID"] = request_id
        return response
