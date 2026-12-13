from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from models.ticket import Status, Ticket
from models.user import User
from repositories.message_repository import MessageRepository
from repositories.ticket_repository import TicketRepository
from schemas.ticket import TicketCreateSchema
from storage.file_storage import FileStorage


class TicketService:
    @staticmethod
    async def create_ticket(db: AsyncSession, files: list[UploadFile], data: TicketCreateSchema, current_user: User):
        attachments = []
        try:
            ticket_data = data.model_dump()
            ticket_data["user_id"] = current_user.id
            ticket = await TicketRepository.create_ticket(db=db, data=ticket_data)
            for file in files:
                path = await FileStorage.save(file=file)
                attachments.append({"filename": file.filename, "path": path.as_posix()})

            await MessageRepository.create_message(
                db=db,
                data={
                    "content": data.content,
                    "ticket_id": ticket.id,
                    "sender_id": current_user.id,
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
    async def get_all_tickets(db: AsyncSession, current_user: User, support_service_id: int = None):
        tickets = await TicketRepository.get_all_tickets(db=db, user=current_user, support_service_id=support_service_id)
        return [
            {
                "uuid": ticket.uuid,
                "subject": ticket.subject,
                "status": ticket.status,
                "priority": ticket.priority,
                "user": ticket.user.full_name,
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
