from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import create_engine

from models.user import Role
from repositories.ticket_repository import TicketRepository


@pytest.mark.asyncio
@pytest.mark.parametrize("role, expected", [(Role.ADMIN, 2), (Role.SUPERUSER, 3)])
async def test_daily_counts_respect_scope_and_zero_fill_utc_days(role, expected):
    now = datetime(2026, 1, 15, 12, tzinfo=timezone.utc)
    today = now.date()
    user = SimpleNamespace(id=1, role=role)
    with create_engine("sqlite://").connect() as conn:
        conn.exec_driver_sql("CREATE TABLE user_department (id INTEGER, user_id INTEGER, department_id INTEGER)")
        conn.exec_driver_sql("INSERT INTO user_department VALUES (1, 1, 10), (2, 2, 20)")
        conn.exec_driver_sql("CREATE TABLE tickets (id INTEGER, assigned_department_id INTEGER, created_at DATETIME)")
        rows = [(0, 10), (0, 20), (0, None), (29, 10), (30, 10), (-1, 10)]
        for index, (age, department) in enumerate(rows):
            created = (today - timedelta(days=age)).isoformat() + " 00:00:00"
            conn.exec_driver_sql("INSERT INTO tickets VALUES (?, ?, ?)", (index, department, created))
        db = SimpleNamespace(execute=AsyncMock(side_effect=conn.execute))
        with patch("repositories.ticket_repository.datetime") as clock:
            clock.now.return_value = now
            counts = await TicketRepository.daily_ticket_counts(db, user)

    assert len(counts) == 30
    assert counts[today.isoformat()] == expected
    assert counts[(today - timedelta(days=29)).isoformat()] == 1
    assert list(counts.values())[1:-1] == [0] * 28
