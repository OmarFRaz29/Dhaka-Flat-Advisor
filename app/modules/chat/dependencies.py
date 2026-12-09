from typing import Annotated

from fastapi import Depends

from app.core.database import SessionDep
from app.integrations.llm.factory import get_llm
from app.modules.chat.repository import ChatRepository
from app.modules.chat.service import ChatService
from app.modules.chat.tools import FlatAdvisorTools


def get_chat_service(session: SessionDep) -> ChatService:
    return ChatService(ChatRepository(session), get_llm(), FlatAdvisorTools(session))


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
