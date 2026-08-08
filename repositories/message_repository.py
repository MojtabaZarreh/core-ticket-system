from sqlalchemy.ext.asyncio import AsyncSession
from models.message import Message
from schemas.message import MessageCreateSchema
from sqlalchemy import select
from sqlalchemy.orm import selectinload

class MessageRepository:
    @staticmethod
    async def get_all_messages(db: AsyncSession) -> list[Message]:
        result =  await db.execute(select(Message))
        return result.scalars().all()
        
    @staticmethod
    async def create_message(db: AsyncSession, data: MessageCreateSchema) -> Message:
        message = Message(
            content=data['content'],
            ticket_id=data['ticket_id'],
            sender_id=data['sender_id'],
            attachment_files=data['attachment_files'],
        )
        db.add(message)
        await db.flush()
        
        result = await db.execute(
            select(Message)
            .options(selectinload(Message.user))
            .where(Message.id == message.id)
        )

        return result.scalar_one()