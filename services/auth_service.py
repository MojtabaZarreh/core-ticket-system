from sqlalchemy.ext.asyncio import AsyncSession
from repositories.user_repository import UserRepository
from core.security import verify_password, create_access_token

class InvalidCredentials(Exception):
    pass

class AuthService:
    @staticmethod
    async def login(db: AsyncSession, username: str, password: str):
        user = await UserRepository.get_user_by_username(db, username)

        if not user:
            raise InvalidCredentials()

        if not verify_password(password, user.hashed_password):
            raise InvalidCredentials()

        token = create_access_token(
            {
                "id": user.id,
                "sub": user.uuid
            }
        )

        return {"access_token": token}