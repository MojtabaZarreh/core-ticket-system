from hashlib import sha256
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from models.support_service import SupportService

support_service_key = APIKeyHeader(
    name="X-Support-Service-Key",
    auto_error=False,
)

def hash_support_service_key(api_key: str) -> str:
    return sha256(api_key.encode("utf-8")).hexdigest()

async def get_current_support_service(api_key: str | None = Depends(support_service_key), db: AsyncSession = Depends(get_db)) -> SupportService:
    if api_key:
        services = await db.scalar(select(SupportService).where(
            SupportService.api_key_hash == hash_support_service_key(api_key), 
            SupportService.is_active.is_(True)))
        if services is not None:
            return services
    raise HTTPException(status_code=401, detail="Invalid support service key")