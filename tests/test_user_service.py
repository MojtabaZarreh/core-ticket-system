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

@pytest.mark.asyncio
async def test_user_directory_includes_all_department_memberships(db_session, monkeypatch):
    from models.department import Department
    from repositories.department_repository import DepartmentRepository
    from repositories.user_repository import UserRepository

    def account(id, role):
        return User(id=id, uuid=str(id), username=f"user{id}", email=f"{id}@example.com",
                    phone=str(id), full_name=None, role=role, is_active=True)

    users = [account(1, "admin"), account(2, "user")]
    departments = [
        Department(id=7, name="Accounting", is_active=True),
        Department(id=8, name="Technical", is_active=False),
    ]
    get_users = AsyncMock(return_value=(users, 12))
    get_departments = AsyncMock(return_value={1: departments})
    monkeypatch.setattr(UserRepository, "get_all_users", get_users)
    monkeypatch.setattr(DepartmentRepository, "get_user_departments", get_departments)

    result, total = await UserService.get_all_users(db_session, limit=2, offset=4)

    assert total == 12
    assert result[0].role == "admin"
    assert [department.model_dump() for department in result[0].departments] == [
        {"id": 7, "name": "Accounting", "is_active": True},
        {"id": 8, "name": "Technical", "is_active": False},
    ]
    assert result[1].departments == []
    get_users.assert_awaited_once_with(db=db_session, limit=2, offset=4)
    get_departments.assert_awaited_once_with(db=db_session, user_ids=[1, 2])


@pytest.mark.asyncio
async def test_department_membership_lookup_skips_empty_pages(db_session):
    from repositories.department_repository import DepartmentRepository

    assert await DepartmentRepository.get_user_departments(db_session, []) == {}
    db_session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_department_membership_lookup_groups_rows(db_session):
    from models.department import Department
    from repositories.department_repository import DepartmentRepository

    accounting = Department(id=1, name="Accounting", is_active=True)
    technical = Department(id=2, name="Technical", is_active=True)
    db_session.execute.return_value = [(5, accounting), (5, technical), (9, technical)]

    result = await DepartmentRepository.get_user_departments(db_session, [5, 9])

    assert result == {5: [accounting, technical], 9: [technical]}
    db_session.execute.assert_awaited_once()
