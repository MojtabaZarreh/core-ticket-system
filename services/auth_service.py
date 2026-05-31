from sqlalchemy.ext.asyncio import AsyncSession
from repositories.user_repository import UserRepository
from core.security import verify_password, create_access_token
from fastapi.responses import JSONResponse

class AuthService:
    @staticmethod
    async def login(db: AsyncSession, username: str, password: str):
        user = await UserRepository.get_user_by_username(db, username)
        if not user:
            return JSONResponse({"detail": "Invalid credentials"}, status_code=401)
        if not verify_password(password, user.hashed_password):
            return JSONResponse({"detail": "Invalid credentials"}, status_code=401)
        
        token = create_access_token(
            {
                "sub": user.username,
                "id": user.id
            }
        )
        
        return {"access_token": token}