from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models.base import Base
from models.department import Department, UserDepartment
from models.support_service import SupportService
from models.ticket import Ticket
from models.user import Role, User
from repositories.ticket_repository import TicketRepository
from services.ticket_service import TicketService


@pytest.fixture
def inbox():
    engine = create_engine("sqlite://")
    tables = [model.__table__ for model in (User, Department, UserDepartment, SupportService, Ticket)]
    Base.metadata.create_all(engine, tables=tables)
    with Session(engine) as session:
        admin = User(id=1, role=Role.ADMIN, username="staff", email="staff@example.org", phone="1", hashed_password="x")
        customer = User(id=2, full_name="Alex Miller", username="alex", email="alex@example.org", phone="2", hashed_password="x")
        session.add_all([
            admin, customer, Department(id=1, name="Sales"), Department(id=2, name="Finance"),
            UserDepartment(user_id=1, department_id=1),
            SupportService(id=1, name="Store", slug="store", domain="store.example.org"),
            Ticket(uuid="abc12345-xyz", subject="Order", user_id=2, assigned_agent_id=1, assigned_department_id=1,
                   priority="high", created_at=datetime(2026, 1, 1, 23, 59, 59)),
            Ticket(subject="Billing", user_id=2, assigned_agent_id=1, assigned_department_id=2,
                   priority="high", created_at=datetime(2026, 1, 1, 12)),
            Ticket(subject="Delivery", external_user_id="ext-7", support_service_id=1,
                   priority="low", created_at=datetime(2026, 1, 2)),
        ])
        session.flush()
        db = SimpleNamespace(scalars=AsyncMock(side_effect=session.scalars), scalar=AsyncMock(side_effect=session.scalar))
        yield db, admin


@pytest.mark.asyncio
@pytest.mark.parametrize("options, expected", [
    ({"assignment": "mine"}, "Order"),
    ({"assignment": "unassigned"}, "Delivery"),
    ({"created_from": date(2026, 1, 1), "created_to": date(2026, 1, 1)}, "Order"),
    ({"search": "miller"}, "Order"),
    ({"search": "#ABC12345"}, "Order"),
    ({"search": "ext-7"}, "Delivery"),
])
async def test_filters_only_return_visible_rows(inbox, options, expected):
    rows, total = await TicketRepository.get_all_tickets(*inbox, **options)
    assert total == 1
    assert [row.subject for row in rows] == [expected]


@pytest.mark.asyncio
async def test_priority_sort_precedes_pagination(inbox):
    rows, total = await TicketRepository.get_all_tickets(*inbox, limit=1, sort="priority")
    assert total == 2
    assert rows[0].subject == "Order"


@pytest.mark.asyncio
async def test_reversed_date_range_is_rejected():
    with pytest.raises(HTTPException) as error:
        await TicketService.get_all_tickets(AsyncMock(), User(), created_from=date(2026, 2, 1), created_to=date(2026, 1, 1))
    assert error.value.status_code == 422
