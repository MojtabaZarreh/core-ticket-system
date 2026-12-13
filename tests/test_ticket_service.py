from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from schemas.ticket import TicketCreateSchema
from services.ticket_service import TicketService


@pytest.mark.asyncio
async def test_create_ticket_service():
    db = AsyncMock()
    current_user = SimpleNamespace(id=1)
    data = TicketCreateSchema(subject="test", priority="high", content="hello", assigned_department_id=2)
    ticket = SimpleNamespace(id=10, uuid="abc")

    with (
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
