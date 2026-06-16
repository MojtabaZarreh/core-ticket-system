import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from services.ticket_service import TicketService


@pytest.mark.asyncio
async def test_create_ticket_service():
    db = AsyncMock()

    db.begin = MagicMock()
    db.begin.return_value.__aenter__ = AsyncMock(return_value=None)
    db.begin.return_value.__aexit__ = AsyncMock(return_value=None)

    current_user = type("User", (), {"id": 1})()

    data = type("Data", (), {
        "content": "hello",
        "model_dump": lambda self=None: {
            "subject": "test",
            "priority": "high",
            "content": "hello"
        }
    })()

    fake_ticket = type("Ticket", (), {"id": 10, "uuid": "abc"})()

    with patch(
        "services.ticket_service.TicketRepository.create_ticket",
        new_callable=AsyncMock
    ) as mock_create_ticket, patch(
        "services.ticket_service.MessageRepository.create_message",
        new_callable=AsyncMock
    ) as mock_create_message:

        mock_create_ticket.return_value = fake_ticket
        mock_create_message.return_value = None

        result = await TicketService.create_ticket(
            db=db,
            data=data,
            current_user=current_user
        )

        mock_create_ticket.assert_called_once()
        mock_create_message.assert_called_once_with(
            db=db,
            data={
                "content": "hello",
                "ticket_id": 10,
                "sender_id": 1
            }
        )

        assert result == fake_ticket