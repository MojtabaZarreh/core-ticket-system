from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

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
