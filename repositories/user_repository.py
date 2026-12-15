from sqlalchemy.ext.asyncio import AsyncSession
from models.user import User, Role
from schemas.user import UserCreateSchema, UserUpdateSchema
from core.security import hash_password
from sqlalchemy import select, text, update

class UserRepository:
    @staticmethod
    async def get_user_by_username(db: AsyncSession, data: str):
        username = data
        result = await db.execute(select(User).where(User.username==username))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_by_email(db: AsyncSession, data: str):
        email = data
        result = await db.execute(select(User).where(User.email==email))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_by_uuid(db: AsyncSession, data: str, *, lock: bool = False) -> User | None:
        stmt = select(User).where(User.uuid == data)
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        return await db.scalar(stmt)
    
    @staticmethod
    async def get_user_by_id(db: AsyncSession, data: int):
        user_id = data
        result = await db.execute(select(User).where(User.id==user_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema) -> User:
        username = data.email if data.username is None else data.username
        hashed_password = hash_password(data.password)
        user = User(
            username=username,
            email=data.email,
            phone=data.phone,
            hashed_password=hashed_password,
            full_name=data.full_name,
            role=data.role
        )

        db.add(user)
        await db.flush()
        return user
    
    @staticmethod
    async def mark_email_verified(db: AsyncSession, email: str) -> bool:
        result = await db.execute(
            update(User)
            .where(User.email == email)
            .values(is_email_verified=True)
            .returning(User.id)
        )
        user_id = result.scalar_one_or_none()
        await db.commit()
        return user_id is not None

    @staticmethod
    async def get_all_users(db: AsyncSession) -> list[User]:
        result = await db.execute(select(User))
        return result.scalars().all()
    
    @staticmethod
    async def has_admin(db: AsyncSession) -> bool:
        stmt = select(User.id).where(User.role == Role.ADMIN).limit(1)
        return (await db.scalar(stmt)) is not None
    
    @staticmethod
    async def create_initial_superuser(db: AsyncSession, data: UserCreateSchema) -> User | None:
        async with db.begin():
            await db.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))
            if await UserRepository.has_admin(db):
                return None
            data.role = Role.ADMIN
            user = await UserRepository.create_user(db=db, data=data)
            user.has_global_ticket_access = True
            return user

    @staticmethod
    async def grant_global_ticket_access(db: AsyncSession, username: str) -> bool:
        stmt = (
            update(User)
            .where(User.username == username, User.role == Role.ADMIN, User.is_active.is_(True))
            .values(has_global_ticket_access=True)
            .returning(User.id)
        )
        async with db.begin():
            return (await db.scalar(stmt)) is not None
    
    @staticmethod
    async def update_user(db: AsyncSession, user: User, data: UserUpdateSchema) -> User:
        update_data = data.model_dump(exclude_unset=True, exclude_none=True)
        if update_data.get("email", user.email) != user.email:
            update_data["is_email_verified"] = False
        if "password" in update_data:
            update_data["hashed_password"] = hash_password(update_data.pop("password"))
        
        for field, value in update_data.items():
            setattr(user, field, value)
            
        await db.commit()
        await db.refresh(user)
        
        return user
    
    @staticmethod
    async def deactivate_user(db: AsyncSession, user: User) -> User:
        user.is_active = False
        await db.commit()
        return user
