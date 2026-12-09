from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.chat.models import Conversation, Message


class ChatRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_conversation(self, user_id: int, title: str) -> Conversation:
        conv = Conversation(user_id=user_id, title=title[:80])
        self.session.add(conv)
        await self.session.commit()
        await self.session.refresh(conv)
        return conv

    async def get_conversation(self, conversation_id: int, user_id: int) -> Optional[Conversation]:
        """Shudhu nijer conversation: onner id dile None (mane 404)."""
        return await self.session.scalar(select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id))

    async def list_conversations(self, user_id: int) -> Sequence[Conversation]:
        return (await self.session.scalars(select(Conversation).where(Conversation.user_id == user_id)
                                           .order_by(Conversation.id.desc()))).all()

    async def list_messages(self, conversation_id: int) -> Sequence[Message]:
        return (await self.session.scalars(select(Message).where(Message.conversation_id == conversation_id)
                                           .order_by(Message.id))).all()

    async def add_message(self, conversation_id: int, role: str, content: str,
                          tool_calls: Optional[list] = None) -> Message:
        msg = Message(conversation_id=conversation_id, role=role, content=content, tool_calls=tool_calls)
        self.session.add(msg)
        await self.session.commit()
        await self.session.refresh(msg)
        return msg
