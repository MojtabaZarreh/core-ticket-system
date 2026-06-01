from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from core.security import decode_access_token
from repositories.user_repository import UserRepository
from fastapi import HTTPException

security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: AsyncSession = Depends(get_db)):
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        _uuid = payload.get("sub")
        user = await UserRepository.get_user_by_uuid(db=db, data=_uuid)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid token")        
        return user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")  
