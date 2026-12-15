from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from models.message import Message
from models.ticket import Status, Ticket
from models.user import Role, User
from repositories.message_repository import MessageRepository
from repositories.ticket_repository import TicketRepository
from schemas.message import MessageCreateSchema
from storage.file_storage import FileStorage


class MessageService:
    @staticmethod
    async def get_all_messages(db: AsyncSession):
        return await MessageRepository.get_all_messages(db=db)

    @staticmethod
    async def create_message(
        db: AsyncSession, data: MessageCreateSchema, files: list[UploadFile], ticket: Ticket, current_user: User
    ) -> Message:
        return await MessageService._create_message(
            db=db, content=data.content, files=files, ticket=ticket, sender=current_user
        )

    @staticmethod
    async def create_external_reply(
        db: AsyncSession,
        ticket_uuid: str,
        support_service_id: int,
        external_user_id: str,
        content: str,
        files: list[UploadFile] | None = None,
    ) -> Message:
        try:
            ticket = await TicketRepository.get_external_ticket_by_uuid(
                db=db,
                ticket_uuid=ticket_uuid,
                support_service_id=support_service_id,
                external_user_id=external_user_id,
                lock=True,
            )
            if ticket is None:
                raise HTTPException(status_code=404, detail="Ticket not found")
            if ticket.status == Status.CLOSED:
                raise HTTPException(status_code=409, detail="Ticket is closed")
        except Exception:
            await db.rollback()
            raise

        return await MessageService._create_message(
            db=db, content=content, files=files or [], ticket=ticket, sender=None
        )

    @staticmethod
    async def _create_message(
        db: AsyncSession, content: str, files: list[UploadFile], ticket: Ticket, sender: User | None
    ) -> Message:
        attachments = []
        try:
            attachments = await FileStorage.save_attachments(files)
            message = await MessageRepository.create_message(
                db=db,
                data={
                    "content": content,
                    "ticket_id": ticket.id,
                    "sender_id": sender.id if sender is not None else None,
                    "attachment_files": attachments or None,
                },
            )
            if (
                sender is not None
                and sender.role in (Role.ADMIN, Role.SUPERUSER)
                and ticket.assigned_agent_id is None
                and ticket.status == Status.OPEN
            ):
                await TicketRepository.assign_first_responder(db=db, ticket_id=ticket.id, user_id=sender.id)

            await db.commit()
            return message
        except Exception:
            await db.rollback()
            FileStorage.remove_attachments(attachments)
            raise
