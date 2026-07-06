import time
import uuid
from datetime import datetime, timezone
from starlette.middleware.base import BaseHTTPMiddleware
from core.logger import logger


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        
        request_id = str(uuid.uuid4())
        start_perf = time.perf_counter()
        start_time = datetime.now(timezone.utc)
        ip = request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown")

        request.state.request_id = request_id
        request.state.ip = ip
        request.state.start_time = start_time

        try:
            response = await call_next(request)
            duration = (time.perf_counter() - start_perf) * 1000
            logger.info(
                f"[{request_id}] | "
                f"time={start_time.isoformat()} | "
                f"ip={ip} | "
                f"{request.method} {request.url.path} | "
                f"{response.status_code} | "
                f"{duration:.2f} ms"
            )
            response.headers["X-Request-ID"] = request_id
            return response

        except Exception:
            duration = (time.perf_counter() - start_perf) * 1000
            logger.exception(
                f"[{request_id}] | "
                f"time={start_time.isoformat()} | "
                f"ip={ip} | "
                f"{request.method} {request.url.path} | "
                f"FAILED | "
                f"{duration:.2f} ms"
            )
            raise