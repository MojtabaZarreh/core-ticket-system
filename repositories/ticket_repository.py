from datetime import date, datetime, timedelta, timezone

from sqlalchemy import Date, case, cast, func, or_, select, true, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.elements import ColumnElement

from models.department import UserDepartment
from models.message import Message
from models.ticket import Status, Ticket
from models.user import Role, User


class TicketRepository:
    @staticmethod
    def visible_to(user: User) -> ColumnElement[bool]:
        if user.role == Role.SUPERUSER:
            return true()
        if user.role != Role.ADMIN:
            return Ticket.user_id == user.id

        is_department_member = (
            select(UserDepartment.id)
            .where(
                UserDepartment.user_id == user.id,
                UserDepartment.department_id == Ticket.assigned_department_id,
            )
            .correlate(Ticket)
            .exists()
        )
        return or_(Ticket.assigned_department_id.is_(None), is_department_member)

    @staticmethod
    async def create_ticket(db: AsyncSession, data: dict) -> Ticket:
        ticket = Ticket(
            subject=data["subject"],
            priority=data["priority"],
            assigned_department_id=data.get("assigned_department_id"),
            user_id=data["user_id"],
            support_service_id=data.get("support_service_id"),
            external_user_id=data.get("external_user_id"),
        )
        db.add(ticket)
        await db.flush()
        return ticket

    @staticmethod
    async def get_all_tickets(
        db: AsyncSession,
        user: User,
        support_service_id: int | None = None,
        limit: int = 50,
        offset: int = 0,
        status: str | None = None,
        priority: str | None = None,
        origin: str | None = None,
        search: str | None = None,
        assignment: str | None = None,
        created_from: date | None = None,
        created_to: date | None = None,
        sort: str = "newest",
    ) -> tuple[list[Ticket], int]:
        conditions = [TicketRepository.visible_to(user)]
        if support_service_id is not None:
            conditions.append(Ticket.support_service_id == support_service_id)
        if status:
            conditions.append(Ticket.status == status)
        if priority:
            conditions.append(Ticket.priority == priority)
        if origin == "native":
            conditions.append(Ticket.support_service_id.is_(None))
        elif origin == "external":
            conditions.append(Ticket.support_service_id.is_not(None))
        if assignment == "mine":
            conditions.append(Ticket.assigned_agent_id == user.id)
        elif assignment == "unassigned":
            conditions.append(Ticket.assigned_agent_id.is_(None))
        elif assignment == "assigned":
            conditions.append(Ticket.assigned_agent_id.is_not(None))
        if created_from:
            conditions.append(Ticket.created_at >= created_from)
        if created_to and created_to < date.max:
            conditions.append(Ticket.created_at < created_to + timedelta(days=1))
        if search and search.strip():
            term = search.strip()
            conditions.append(or_(
                Ticket.subject.icontains(term, autoescape=True),
                Ticket.uuid.istartswith(term.removeprefix("#"), autoescape=True) if term != "#" else Ticket.uuid == term,
                Ticket.external_user_id.icontains(term, autoescape=True),
                Ticket.user.has(User.full_name.icontains(term, autoescape=True)),
            ))

        priority_order = case({"low": 1, "medium": 2, "high": 3}, value=Ticket.priority, else_=0)
        ordering = {
            "oldest": (Ticket.created_at.asc(), Ticket.id.asc()),
            "priority": (priority_order.desc(), Ticket.created_at.desc(), Ticket.id.desc()),
            "low_first": (priority_order.asc(), Ticket.created_at.desc(), Ticket.id.desc()),
            "subject": (Ticket.subject.asc(), Ticket.id.asc()),
            "subject_desc": (Ticket.subject.desc(), Ticket.id.desc()),
            "status_desc": (Ticket.status.desc(), Ticket.id.desc()),
            "status": (Ticket.status.asc(), Ticket.id.desc()),
        }.get(sort, (Ticket.created_at.desc(), Ticket.id.desc()))
        stmt = (
            select(Ticket)
            .options(
                selectinload(Ticket.user),
                selectinload(Ticket.assigned_agent),
                selectinload(Ticket.assigned_department),
                selectinload(Ticket.support_service),
            )
            .where(*conditions)
            .order_by(*ordering)
            .offset(offset)
            .limit(limit)
        )
        tickets = await db.scalars(stmt)
        total = await db.scalar(select(func.count(Ticket.id)).where(*conditions))
        return list(tickets.all()), total or 0

    @staticmethod
    async def daily_ticket_counts(db: AsyncSession, user: User) -> dict[str, int]:
        # Ticket.created_at stores naive UTC timestamps.
        today = datetime.now(timezone.utc).date()
        start = today - timedelta(days=29)
        day = func.date(Ticket.created_at, type_=Date)
        stmt = (
            select(day, func.count(Ticket.id))
            .where(TicketRepository.visible_to(user), Ticket.created_at >= start, Ticket.created_at < today + timedelta(days=1))
            .group_by(day)
            .order_by(day)
        )
        counts = dict((await db.execute(stmt)).all())
        days = (start + timedelta(days=i) for i in range(30))
        return {day.isoformat(): counts.get(day, 0) for day in days}

    @staticmethod
    async def count_tickets_by_status(db: AsyncSession, user: User) -> dict[str, int]:
        stmt = (
            select(Ticket.status, func.count(Ticket.id))
            .where(TicketRepository.visible_to(user))
            .group_by(Ticket.status)
        )
        return {status: count for status, count in (await db.execute(stmt)).all()}

    @staticmethod
    async def list_external_tickets(
        db: AsyncSession,
        support_service_id: int,
        external_user_id: str,
        limit: int,
        offset: int,
    ) -> list[Ticket]:
        stmt = (
            select(Ticket)
            .where(
                *TicketRepository._external_owner_conditions(support_service_id, external_user_id)
            )
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list((await db.scalars(stmt)).all())

    @staticmethod
    async def get_ticket_by_uuid(db: AsyncSession, ticket_uuid: str, user: User) -> Ticket | None:
        stmt = (
            select(Ticket)
            .options(
                selectinload(Ticket.messages).selectinload(Message.user),
                selectinload(Ticket.user),
                selectinload(Ticket.assigned_agent),
                selectinload(Ticket.assigned_department),
                selectinload(Ticket.support_service),
            )
            .where(Ticket.uuid == ticket_uuid, TicketRepository.visible_to(user))
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def can_read_attachment(db: AsyncSession, path: str, user: User) -> bool:
        stmt = (
            select(Message.id)
            .join(Ticket, Ticket.id == Message.ticket_id)
            .where(
                TicketRepository.visible_to(user),
                cast(Message.attachment_files, JSONB).contains([{"path": path}]),
            )
            .limit(1)
        )
        return (await db.scalar(stmt)) is not None

    @staticmethod
    async def assign_first_responder(db: AsyncSession, ticket_id: int, user_id: int) -> None:
        await db.execute(
            update(Ticket)
            .where(Ticket.id == ticket_id, Ticket.assigned_agent_id.is_(None), Ticket.status == Status.OPEN)
            .values(assigned_agent_id=user_id, status=Status.IN_PROGRESS)
        )

    @staticmethod
    def _external_owner_conditions(support_service_id: int, external_user_id: str,) -> tuple[ColumnElement[bool], ColumnElement[bool]]:
        return (
            Ticket.support_service_id == support_service_id,
            Ticket.external_user_id == external_user_id,
        )

    @staticmethod
    async def get_external_ticket_by_uuid(
        db: AsyncSession,
        ticket_uuid: str,
        support_service_id: int,
        external_user_id: str,
        *,
        lock: bool = False,
    ) -> Ticket | None:
        stmt = select(Ticket).where(
            Ticket.uuid == ticket_uuid,
            *TicketRepository._external_owner_conditions(support_service_id, external_user_id),
        )
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        else:
            stmt = stmt.options(selectinload(Ticket.messages))
        return await db.scalar(stmt)

    @staticmethod
    async def get_external_ticket_message(
        db: AsyncSession,
        ticket_uuid: str,
        message_uuid: str,
        support_service_id: int,
        external_user_id: str,
    ) -> Message | None:
        stmt = (
            select(Message)
            .join(Ticket, Ticket.id == Message.ticket_id)
            .where(
                Ticket.uuid == ticket_uuid,
                Message.uuid == message_uuid,
                *TicketRepository._external_owner_conditions(support_service_id, external_user_id),
            )
        )
        return await db.scalar(stmt)
