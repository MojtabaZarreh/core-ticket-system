from datetime import date

from fastapi import HTTPException, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from models.ticket import Status, Ticket
from models.user import User
from repositories.department_repository import DepartmentRepository
from repositories.message_repository import MessageRepository
from repositories.ticket_repository import TicketRepository
from schemas.ticket import (
    ExternalTicketCreateSchema,
    ExternalTicketDetailResponse,
    ExternalTicketMessageResponse,
    TicketCreateSchema,
)
from storage.file_storage import FileStorage


class TicketService:
    @staticmethod
    async def create_ticket(
        db: AsyncSession, files: list[UploadFile], data: TicketCreateSchema, current_user: User
    ) -> Ticket:
        department = await DepartmentRepository.get_department_by_id(db=db, department_id=data.assigned_department_id)
        if department is None:
            raise HTTPException(status_code=404, detail="Department not found")

        ticket_data = data.model_dump()
        ticket_data["user_id"] = current_user.id
        return await TicketService._create_ticket(db=db, files=files, ticket_data=ticket_data)

    @staticmethod
    async def create_external_ticket(
        db: AsyncSession,
        data: ExternalTicketCreateSchema,
        support_service_id: int,
        external_user_id: str,
        files: list[UploadFile] | None = None,
    ) -> Ticket:
        if data.assigned_department_id is not None:
            department = await DepartmentRepository.get_department_by_id(db, data.assigned_department_id)
            if department is None: 
                raise HTTPException(status_code=404, detail="Department not found")
            
        ticket_data = data.model_dump()
        ticket_data.update(
            user_id=None,
            support_service_id=support_service_id,
            external_user_id=external_user_id,
        )
        return await TicketService._create_ticket(db=db, files=files or [], ticket_data=ticket_data)

    @staticmethod
    async def _create_ticket(db: AsyncSession, files: list[UploadFile], ticket_data: dict) -> Ticket:
        attachments = []
        try:
            ticket = await TicketRepository.create_ticket(db=db, data=ticket_data)
            attachments = await FileStorage.save_attachments(files)

            await MessageRepository.create_message(
                db=db,
                data={
                    "content": ticket_data["content"],
                    "ticket_id": ticket.id,
                    "sender_id": ticket_data["user_id"],
                    "attachment_files": attachments or None,
                },
            )
            await db.commit()
            return ticket
        except IntegrityError as exc:
            await db.rollback()
            FileStorage.remove_attachments(attachments)
            raise HTTPException(status_code=409, detail="Could not create ticket") from exc
        except Exception:
            await db.rollback()
            FileStorage.remove_attachments(attachments)
            raise

    @staticmethod
    async def get_all_tickets(
        db: AsyncSession, current_user: User, support_service_id: int | None = None,
        limit: int = 50, offset: int = 0,
        status: str | None = None, priority: str | None = None,
        origin: str | None = None, search: str | None = None,
        assignment: str | None = None, created_from: date | None = None,
        created_to: date | None = None, sort: str = "newest",
    ):
        if created_from and created_to and created_from > created_to:
            raise HTTPException(status_code=422, detail="Invalid date range")
        tickets, total = await TicketRepository.get_all_tickets(
            db=db,
            user=current_user,
            support_service_id=support_service_id,
            limit=limit,
            offset=offset,
            status=status,
            priority=priority,
            origin=origin,
            search=search,
            assignment=assignment,
            created_from=created_from,
            created_to=created_to,
            sort=sort,
        )
        items = [
            {
                "uuid": ticket.uuid,
                "subject": ticket.subject,
                "status": ticket.status,
                "priority": ticket.priority,
                "user": ticket.user.full_name if ticket.user else ticket.external_user_id,
                "assigned_department": ticket.assigned_department.name if ticket.assigned_department else None,
                "assigned_agent": ticket.assigned_agent.full_name if ticket.assigned_agent else None,
                "support_service": ticket.support_service,
                "created_at": ticket.created_at,
            }
            for ticket in tickets
        ]
        return items, total

    @staticmethod
    async def get_ticket_by_uuid(db: AsyncSession, ticket_uuid: str, current_user: User) -> Ticket:
        ticket = await TicketRepository.get_ticket_by_uuid(db=db, ticket_uuid=ticket_uuid, user=current_user)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return ticket

    @staticmethod
    async def close_ticket(db: AsyncSession, ticket_uuid: str, current_user: User):
        ticket = await TicketService.get_ticket_by_uuid(db=db, ticket_uuid=ticket_uuid, current_user=current_user)
        ticket.status = Status.CLOSED
        await db.commit()
        return ticket

    @staticmethod
    async def get_external_ticket_detail(db: AsyncSession, ticket_uuid: str, support_service_id: int, external_user_id: str) -> ExternalTicketDetailResponse:
        ticket = await TicketRepository.get_external_ticket_by_uuid(
            db=db,
            ticket_uuid=ticket_uuid,
            support_service_id=support_service_id,
            external_user_id=external_user_id,
        )
        if ticket is None:
            raise HTTPException(status_code=404, detail="Ticket not found")

        messages = sorted(ticket.messages, key=lambda message: (message.created_at, message.id))

        return ExternalTicketDetailResponse(
            uuid=ticket.uuid,
            subject=ticket.subject,
            priority=ticket.priority,
            status=ticket.status,
            created_at=ticket.created_at,
            updated_at=ticket.updated_at,
            messages=[
                ExternalTicketMessageResponse.from_message(message, ticket_uuid=ticket.uuid)
                for message in messages
            ],
        )
