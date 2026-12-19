from sqlalchemy.ext.asyncio import AsyncSession
from models.user import User, Role
from schemas.user import InitialSuperuserSchema, UserCreateSchema, UserUpdateSchema
from core.security import hash_password
from sqlalchemy import func, select, text, update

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
    async def get_user_by_uuid(db: AsyncSession, data: str):
        user_uuid = data
        result = await db.execute(select(User).where(User.uuid==user_uuid))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_by_id(db: AsyncSession, data: int):
        user_id = data
        result = await db.execute(select(User).where(User.id==user_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema | InitialSuperuserSchema) -> User:
        hashed_password = hash_password(data.password)
        user = User(
            username=data.username,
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
    async def get_all_users(db: AsyncSession, limit: int, offset: int) -> tuple[list[User], int]:
        users = await db.scalars(select(User).order_by(User.id).offset(offset).limit(limit))
        total = await db.scalar(select(func.count(User.id)))
        return list(users.all()), total or 0
    
    @staticmethod
    async def has_admin(db: AsyncSession, *, active_only: bool = False) -> bool:
        stmt = select(User.id).where(User.role.in_((Role.ADMIN, Role.SUPERUSER))).limit(1)
        if active_only:
            stmt = stmt.where(User.is_active.is_(True))
        return (await db.scalar(stmt)) is not None
    
    @staticmethod
    async def create_initial_superuser(db: AsyncSession, data: InitialSuperuserSchema) -> User | None:
        async with db.begin():
            await db.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))
            if await UserRepository.has_admin(db):
                return None
            return await UserRepository.create_user(db=db, data=data)

    @staticmethod
    async def promote_admin(db: AsyncSession, username: str) -> bool:
        stmt = (
            update(User)
            .where(
                User.username == username,
                User.is_active.is_(True),
                User.role.in_((Role.ADMIN, Role.SUPERUSER)),
            )
            .values(role=Role.SUPERUSER)
            .returning(User.id)
        )
        async with db.begin():
            return (await db.scalar(stmt)) is not None
    
    @staticmethod
    async def update_user(db: AsyncSession, user_uuid: str, data: UserUpdateSchema) -> User | None:
        result = await db.execute(select(User).where(User.uuid==user_uuid))
        user = result.scalar_one_or_none()
                
        if not user:
            return None
        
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
    async def deactivate_user(db: AsyncSession, user_uuid: str):
        result = await db.execute(select(User).where(User.uuid==user_uuid))
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        if user.is_active:
            user.is_active = False
    
            await db.commit()
            await db.refresh(user)
        
        return user
        