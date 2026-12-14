from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from models.user import User
from schemas.user import UserCreateSchema, UserUpdateSchema
from services.user_service import UserService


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


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["update", "deactivate"])
async def test_department_admin_cannot_change_a_global_ticket_admin(db_session, operation):
    actor = SimpleNamespace(has_global_ticket_access=False)
    target = SimpleNamespace(has_global_ticket_access=True)
    with (
        patch("services.user_service.UserRepository.get_user_by_uuid", return_value=target),
        pytest.raises(HTTPException) as error,
    ):
        if operation == "update":
            await UserService.update_user(
                db_session, UserUpdateSchema(full_name="My account"),
                user_uuid="global-admin", current_user=actor,
            )
        else:
            await UserService.deactivate_user(db_session, user_uuid="global-admin", current_user=actor)

    assert error.value.status_code == 403
    db_session.commit.assert_not_awaited()
