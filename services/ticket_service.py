from sqlalchemy.ext.asyncio import AsyncSession
from repositories.ticket_repository import TicketRepository
from repositories.message_repository import MessageRepository
from schemas.ticket import TicketCreateSchema, TicketUpdateSchema
from storage.file_storage import FileStorage

class TicketService:
    @staticmethod
    async def create_ticket(db: AsyncSession, files, data: TicketCreateSchema, current_user):
        try:    
            ticket_data = data.model_dump()
            ticket_data["user_id"] = current_user.id
            ticket = await TicketRepository.create_ticket(db=db, data=ticket_data)
            attachments = []
            
            if files and len(files) > 0:
                for f in files:
                    path = await FileStorage.save(file=f)
                    attachments.append({"filename": f.filename, "path": path.as_posix()})
    
            await MessageRepository.create_message(db=db, data={
                                                    "content": data.content,
                                                    "ticket_id": ticket.id,
                                                    "sender_id": current_user.id,
                                                    "attachment_files": attachments or None})
            await db.commit()
            return ticket
        except:
            await db.rollback()
            raise
    
    @staticmethod
    async def get_all_tickets(db: AsyncSession, user_id=None):
        tickets = await TicketRepository.get_all_tickets(db=db, user_id=user_id)
        return [
            {
                "uuid": t.uuid,
                "subject": t.subject,
                "status": t.status,
                "priority": t.priority,
                "user": t.user.full_name,
                "assigned_department": t.assigned_department.name if t.assigned_department else None,
                "assigned_agent": t.assigned_agent.full_name if t.assigned_agent else None,
                "created_at": t.created_at
            }
            for t in tickets
        ]
        
    @staticmethod
    async def get_ticket_by_uuid(db: AsyncSession, data: str):
        ticket = await TicketRepository.get_ticket_by_uuid(db=db, data=data)
        return ticket
    
    @staticmethod
    async def close_ticket(db: AsyncSession, ticket_uuid: str, data=TicketUpdateSchema(assigned_agent_id=None, status="closed")):
        ticket = await TicketRepository.get_ticket_by_uuid(db=db, data=ticket_uuid)
        ticket = await TicketRepository.update_ticket(db=db, ticket_id=ticket.id, data=data)
        return ticket