from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from models.message import Message
from models.ticket import Status, Ticket
from models.user import Role, User
from repositories.message_repository import MessageRepository
from repositories.ticket_repository import TicketRepository
from schemas.message import ExternalReplyCreateSchema, MessageCreateSchema
from services.ticket_service import TicketService
from storage.file_storage import FileStorage


class MessageService:
    @staticmethod
    async def get_all_messages(db: AsyncSession):
        return await MessageRepository.get_all_messages(db=db)

    @staticmethod
    async def create_message(
        db: AsyncSession, data: MessageCreateSchema, files: list[UploadFile], ticket: Ticket, current_user: User
    ):
        attachments = []
        try:
            for file in files:
                path = await FileStorage.save(file=file)
                attachments.append({"filename": file.filename, "path": path.as_posix()})

            message = await MessageRepository.create_message(
                db=db,
                data={
                    "content": data.content,
                    "ticket_id": ticket.id,
                    "sender_id": current_user.id,
                    "attachment_files": attachments or None,
                },
            )
            if current_user.role == Role.ADMIN and ticket.assigned_agent_id is None and ticket.status == Status.OPEN:
                await TicketRepository.assign_first_responder(db=db, ticket_id=ticket.id, user_id=current_user.id)

            await db.commit()
            return message
        except Exception:
            await db.rollback()
            FileStorage.remove_attachments(attachments)
            raise

    @staticmethod
    async def create_external_reply(
        db: AsyncSession,
        ticket_uuid: str,
        support_service_id: int,
        external_user_id: str,
        data: ExternalReplyCreateSchema,
    ) -> Message:
        try:
            ticket = await TicketService.get_external_ticket(
                db=db,
                ticket_uuid=ticket_uuid,
                support_service_id=support_service_id,
                external_user_id=external_user_id,
                lock=True,
            )
            if ticket.status == Status.CLOSED:
                raise HTTPException(status_code=409, detail="Ticket is closed")

            message = await MessageRepository.create_message(
                db=db,
                data={
                    "ticket_id": ticket.id,
                    "content": data.content,
                    "sender_id": None,
                    "attachment_files": None,
                },
            )
            await db.commit()
            return message
        except Exception:
            await db.rollback()
            raise
