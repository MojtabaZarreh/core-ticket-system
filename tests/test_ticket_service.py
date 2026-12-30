from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from schemas.ticket import ExternalTicketCreateSchema, TicketCreateSchema
from services.ticket_service import TicketService


@pytest.mark.asyncio
async def test_create_ticket_service():
    db = AsyncMock()
    current_user = SimpleNamespace(id=1)
    data = TicketCreateSchema(subject="test", priority="high", content="hello", assigned_department_id=2)
    ticket = SimpleNamespace(id=10, uuid="abc")

    with (
        patch("services.ticket_service.DepartmentRepository.get_department_by_id", return_value=object()),
        patch("services.ticket_service.TicketRepository.create_ticket", new_callable=AsyncMock) as create_ticket,
        patch("services.ticket_service.MessageRepository.create_message", new_callable=AsyncMock) as create_message,
    ):
        create_ticket.return_value = ticket

        result = await TicketService.create_ticket(db=db, data=data, files=[], current_user=current_user)

        create_ticket.assert_awaited_once()
        create_message.assert_awaited_once_with(
            db=db,
            data={"content": "hello", "ticket_id": 10, "sender_id": 1, "attachment_files": None},
        )
        db.commit.assert_awaited_once()
        assert result == ticket


@pytest.mark.asyncio
async def test_external_ticket_and_initial_message_use_the_external_owner():
    db = AsyncMock()
    data = ExternalTicketCreateSchema(subject="Order", content="Please check my order", assigned_department_id=2)
    ticket = SimpleNamespace(id=12)

    with (
        patch("services.ticket_service.DepartmentRepository.get_department_by_id", return_value=object()),
        patch("services.ticket_service.TicketRepository.create_ticket", new_callable=AsyncMock) as create_ticket,
        patch("services.ticket_service.MessageRepository.create_message", new_callable=AsyncMock) as create_message,
    ):
        create_ticket.return_value = ticket
        result = await TicketService.create_external_ticket(
            db=db, data=data, support_service_id=3, external_user_id="42"
        )

    create_ticket.assert_awaited_once_with(
        db=db,
        data={
            "subject": "Order",
            "content": "Please check my order",
            "priority": "low",
            "assigned_department_id": 2,
            "user_id": None,
            "support_service_id": 3,
            "external_user_id": "42",
        },
    )
    create_message.assert_awaited_once_with(
        db=db,
        data={
            "content": "Please check my order",
            "ticket_id": 12,
            "sender_id": None,
            "attachment_files": None,
        },
    )
    db.commit.assert_awaited_once()
    assert result is ticket


@pytest.mark.asyncio
async def test_external_ticket_rolls_back_if_its_initial_message_cannot_be_saved():
    db = AsyncMock()
    data = ExternalTicketCreateSchema(subject="Order", content="Please check my order", assigned_department_id=2)

    with (
        patch("services.ticket_service.DepartmentRepository.get_department_by_id", return_value=object()),
        patch(
            "services.ticket_service.TicketRepository.create_ticket",
            new_callable=AsyncMock,
            return_value=SimpleNamespace(id=12),
        ),
        patch(
            "services.ticket_service.MessageRepository.create_message",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Could not save message"),
        ),
        pytest.raises(RuntimeError, match="Could not save message"),
    ):
        await TicketService.create_external_ticket(
            db=db, data=data, support_service_id=3, external_user_id="42"
        )

    db.rollback.assert_awaited_once()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_native_ticket_with_missing_department_returns_not_found():
    data = TicketCreateSchema(subject="test", priority="low", content="hello", assigned_department_id=2)
    with (
        patch("services.ticket_service.DepartmentRepository.get_department_by_id", return_value=None),
        patch("services.ticket_service.TicketRepository.create_ticket") as create_ticket,
        pytest.raises(HTTPException) as error,
    ):
        await TicketService.create_ticket(AsyncMock(), [], data, SimpleNamespace(id=1))

    assert error.value.status_code == 404
    create_ticket.assert_not_awaited()
