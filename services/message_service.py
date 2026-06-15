from sqlalchemy.ext.asyncio import AsyncSession
from repositories.message_repository import MessageRepository
from schemas.message import MessageCreateSchema

class MessageService:
    @staticmethod
    async def get_all_messages(db: AsyncSession):
        return await MessageRepository.get_all_messages(db=db)
        
    @staticmethod
    async def create_message(db: AsyncSession, data: MessageCreateSchema, current_user):
        message_data = data.model_dump()
        message_data['sender_id'] = current_user.id
        return await MessageRepository.create_message(db=db, data=message_data)