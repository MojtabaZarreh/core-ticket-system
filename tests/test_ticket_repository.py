import pytest
from repositories.ticket_repository import TicketRepository
from unittest.mock import AsyncMock, MagicMock
from models.ticket import Ticket


@pytest.fixture
def db_session():
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    return session


@pytest.mark.asyncio
async def test_create_ticket(db_session):

    data = {
        "subject": "یک تیکیت تستی",
        "priority": "high",
        "status": "open",
        "user_id": 19,
        "assigned_agent_id": None
    }

    ticket = await TicketRepository.create_ticket(
        db=db_session,
        data=data
    )

    assert isinstance(ticket, Ticket)
    assert ticket.subject == data["subject"]
    assert ticket.priority == data["priority"]
    assert ticket.user_id == data["user_id"]

    db_session.add.assert_called_once()
    db_session.commit.assert_awaited_once()
    db_session.refresh.assert_awaited_once_with(ticket)