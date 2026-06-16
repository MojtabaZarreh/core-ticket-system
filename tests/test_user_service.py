import pytest
from services.user_service import UserService
from schemas.user import UserCreateSchema
from models.user import User
from unittest.mock import AsyncMock, MagicMock

@pytest.fixture
def db_session():
    session = AsyncMock()
    session.add = MagicMock()     
    session.commit = AsyncMock()  
    session.refresh = AsyncMock()    

    return session

@pytest.mark.asyncio
async def test_create_user(db_session):
    data = UserCreateSchema(
        phone="09941047241",
        email="ma2mmd@yahoo.com",
        username="mammd",
        password="v#437398eWRKJHi%^@#ejBDL",
    )
    
    user = await UserService.create_user(db=db_session, data=data)
    
    assert user is not None
    assert user.username == 'mammd'
    assert user.email == 'ma2mmd@yahoo.com'
    assert isinstance(user, User)