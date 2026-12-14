from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from services.department_service import DepartmentService


@pytest.mark.asyncio
async def test_assignment_commits_the_membership():
    db = AsyncMock()

    with (
        patch("services.department_service.DepartmentRepository.get_department_by_id", return_value=object()),
        patch("services.department_service.UserRepository.get_user_by_id", return_value=object()),
        patch("services.department_service.DepartmentRepository.assign_user_to_department") as assign,
    ):
        await DepartmentService.assign_user_to_department(db=db, department_id=2, user_id=3)

    assign.assert_awaited_once_with(db=db, department_id=2, user_id=3)
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("department_exists", "user_exists", "detail"),
    [(False, True, "Department not found"), (True, False, "User not found")],
)
async def test_assignment_rejects_missing_records(department_exists, user_exists, detail):
    db = AsyncMock()

    with (
        patch(
            "services.department_service.DepartmentRepository.get_department_by_id",
            return_value=object() if department_exists else None,
        ),
        patch(
            "services.department_service.UserRepository.get_user_by_id",
            return_value=object() if user_exists else None,
        ),
        patch("services.department_service.DepartmentRepository.assign_user_to_department") as assign,
        pytest.raises(HTTPException) as error,
    ):
        await DepartmentService.assign_user_to_department(db=db, department_id=2, user_id=3)

    assert error.value.status_code == 404
    assert error.value.detail == detail
    assign.assert_not_awaited()
    db.commit.assert_not_awaited()
