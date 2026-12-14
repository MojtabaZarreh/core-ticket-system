from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from models.ticket import Status
from schemas.message import ExternalReplyCreateSchema
from schemas.ticket import ExternalTicketDetailResponse
from services.message_service import MessageService


@pytest.mark.asyncio
async def test_external_reply_uses_the_locked_ticket_and_external_sender():
    db = AsyncMock()
    message = SimpleNamespace(uuid="reply")

    with (
        patch(
            "services.message_service.TicketService.get_external_ticket",
            return_value=SimpleNamespace(id=12, status=Status.OPEN),
        ) as get_ticket,
        patch(
            "services.message_service.MessageRepository.create_message",
            return_value=message,
        ) as create_message,
    ):
        result = await MessageService.create_external_reply(
            db, "ticket-uuid", 3, "42", ExternalReplyCreateSchema(content="Customer reply")
        )

    get_ticket.assert_awaited_once_with(
        db=db, ticket_uuid="ticket-uuid", support_service_id=3, external_user_id="42", lock=True
    )
    create_message.assert_awaited_once_with(
        db=db,
        data={"ticket_id": 12, "content": "Customer reply", "sender_id": None, "attachment_files": None},
    )
    db.commit.assert_awaited_once()
    assert result is message


@pytest.mark.asyncio
async def test_closed_external_ticket_rejects_replies():
    db = AsyncMock()
    with (
        patch(
            "services.message_service.TicketService.get_external_ticket",
            return_value=SimpleNamespace(id=12, status=Status.CLOSED),
        ),
        patch("services.message_service.MessageRepository.create_message") as create_message,
        pytest.raises(HTTPException) as error,
    ):
        await MessageService.create_external_reply(
            db, "ticket-uuid", 3, "42", ExternalReplyCreateSchema(content="Customer reply")
        )

    assert error.value.status_code == 409
    create_message.assert_not_awaited()
    db.rollback.assert_awaited_once()
    db.commit.assert_not_awaited()


def test_external_thread_orders_messages_and_exposes_only_public_fields():
    timestamp = datetime(2026, 12, 14)
    ticket = SimpleNamespace(
        uuid="ticket-uuid", subject="Order", priority="low", status=Status.OPEN,
        created_at=timestamp, updated_at=timestamp,
        messages=[
            SimpleNamespace(
                id=2, uuid="staff-message", content="Support reply", created_at=timestamp,
                sender_id=8, user=SimpleNamespace(email="staff@example.test"),
            ),
            SimpleNamespace(id=1, uuid="opening-message", content="Question", created_at=timestamp, sender_id=None),
        ],
    )

    result = ExternalTicketDetailResponse.from_ticket(ticket).model_dump()

    assert result["messages"] == [
        {"uuid": "opening-message", "content": "Question", "created_at": timestamp, "sender": "customer"},
        {"uuid": "staff-message", "content": "Support reply", "created_at": timestamp, "sender": "support"},
    ]
