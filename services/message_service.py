from sqlalchemy.ext.asyncio import AsyncSession
from repositories.message_repository import MessageRepository
from schemas.message import MessageCreateSchema
from storage.file_storage import FileStorage
from repositories.ticket_repository import TicketRepository
from schemas.ticket import TicketUpdateSchema
from models.ticket import Status

class MessageService:
    @staticmethod
    async def get_all_messages(db: AsyncSession):
        return await MessageRepository.get_all_messages(db=db)
        
    @staticmethod
    async def create_message(db: AsyncSession, data: MessageCreateSchema, files, current_user):
        try:
            attachments = []
            
            if files and len(files) > 0:
                for f in files:
                    path = await FileStorage.save(file=f)
                    attachments.append({"filename": f.filename, "path": path.as_posix()})

            message_data = {
                "content": data.content,
                "ticket_id": data.ticket_id,
                "sender_id": current_user.id,
                "attachment_files": attachments or None
            }
            
            message = await MessageRepository.create_message(db=db, data=message_data)
            ticket = await TicketRepository.get_ticket_by_id(db=db, data=message.ticket_id)
            
            if ticket and current_user.role == "admin" and ticket.assigned_agent is None:
                await TicketRepository.update_ticket(
                    db=db,
                    ticket_id=ticket.id,
                    data=TicketUpdateSchema(
                            assigned_agent_id=current_user.id,
                            status=Status.IN_PROGRESS
                        )
                )
                
            await db.commit()
            return message
        except:
            await db.rollback()
            raise
    