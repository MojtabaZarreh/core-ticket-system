from hashlib import sha256

from fastapi import HTTPException, Request
from redis.exceptions import RedisError

from core.redis import redis_client


async def limit_attempts(scope: str, identifier: str, *, limit: int, seconds: int) -> None:
    digest = sha256(identifier.encode()).hexdigest()
    key = f"rate_limit:{scope}:{digest}"
    try:
        async with redis_client.pipeline() as transaction:
            transaction.incr(key)
            transaction.expire(key, seconds, nx=True)
            attempts, _ = await transaction.execute()
    except RedisError as exc:
        raise HTTPException(status_code=503, detail="Authentication temporarily unavailable") from exc

    if attempts > limit:
        raise HTTPException(
            status_code=429,
            detail="Too many attempts",
            headers={"Retry-After": str(seconds)},
        )


async def limit_login(request: Request, username: str) -> None:
    client_host = request.client.host if request.client else "unknown"
    await limit_attempts("login", f"{client_host}:{username.casefold()}", limit=10, seconds=60)
