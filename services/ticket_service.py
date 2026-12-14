from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from models.ticket import Status, Ticket
from models.user import User
from repositories.message_repository import MessageRepository
from repositories.ticket_repository import TicketRepository
from schemas.ticket import ExternalTicketCreateSchema, TicketCreateSchema, ExternalTicketDetailResponse, ExternalTicketMessageResponse
from storage.file_storage import FileStorage


class TicketService:
    @staticmethod
    async def create_ticket(
        db: AsyncSession, files: list[UploadFile], data: TicketCreateSchema, current_user: User
    ) -> Ticket:
        ticket_data = data.model_dump()
        ticket_data["user_id"] = current_user.id
        return await TicketService._create_ticket(db=db, files=files, ticket_data=ticket_data)

    @staticmethod
    async def create_external_ticket(
        db: AsyncSession,
        data: ExternalTicketCreateSchema,
        support_service_id: int,
        external_user_id: str,
    ) -> Ticket:
        ticket_data = data.model_dump()
        ticket_data.update(
            user_id=None,
            support_service_id=support_service_id,
            external_user_id=external_user_id,
        )
        return await TicketService._create_ticket(db=db, files=[], ticket_data=ticket_data)

    @staticmethod
    async def _create_ticket(db: AsyncSession, files: list[UploadFile], ticket_data: dict) -> Ticket:
        attachments = []
        try:
            ticket = await TicketRepository.create_ticket(db=db, data=ticket_data)
            for file in files:
                path = await FileStorage.save(file=file)
                attachments.append({"filename": file.filename, "path": path.as_posix()})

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
        except Exception:
            await db.rollback()
            FileStorage.remove_attachments(attachments)
            raise

    @staticmethod
    async def get_all_tickets(db: AsyncSession, current_user: User, support_service_id: int | None = None):
        tickets = await TicketRepository.get_all_tickets(db=db, user=current_user, support_service_id=support_service_id)
        return [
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
                ExternalTicketMessageResponse(
                    uuid=message.uuid,
                    content=message.content,
                    sender="customer" if message.sender_id is None else "support",
                    created_at=message.created_at,
                )
                for message in messages
            ],
        )
