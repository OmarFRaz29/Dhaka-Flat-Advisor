from fastapi import APIRouter

from app.modules.auth.dependencies import CurrentUser
from app.modules.chat.dependencies import ChatServiceDep
from app.modules.chat.schemas import ChatRequest, ChatResponse, ConversationOut, MessageOut

router = APIRouter(prefix="/chat", tags=["chat (LLM + tools + RAG)"])


@router.post("", response_model=ChatResponse)
async def chat(data: ChatRequest, service: ChatServiceDep, user: CurrentUser):
    return await service.chat(user, data)


@router.get("/conversations", response_model=list[ConversationOut])
async def conversations(service: ChatServiceDep, user: CurrentUser):
    return await service.list_conversations(user)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
async def conversation_messages(conversation_id: int, service: ChatServiceDep, user: CurrentUser):
    return await service.messages(user, conversation_id)
