import json

from app.core.errors import NotFoundError
from app.integrations.llm.base import LLMClient, LLMMessage
from app.modules.auth.models import User
from app.modules.chat.prompt import SYSTEM_PROMPT
from app.modules.chat.repository import ChatRepository
from app.modules.chat.schemas import ChatRequest, ChatResponse, ToolCallInfo
from app.modules.chat.tools import FlatAdvisorTools

MAX_TOOL_ROUNDS = 4       # model infinite tool loop e porle thamabo
MAX_HISTORY = 8           # LLM ke shesh koyta message dibo (Groq free tier e token/minute kom)


class ChatService:
    def __init__(self, repo: ChatRepository, llm: LLMClient, tools: FlatAdvisorTools):
        self.repo, self.llm, self.tools = repo, llm, tools

    async def chat(self, user: User, req: ChatRequest) -> ChatResponse:
        # 1) Conversation: age-r ta (shudhu nijer) ba notun
        if req.conversation_id is not None:
            conv = await self.repo.get_conversation(req.conversation_id, user.id)
            if conv is None:
                raise NotFoundError("Conversation not found")
            past = [LLMMessage(role=m.role, content=m.content) for m in await self.repo.list_messages(conv.id)]
        else:
            conv = await self.repo.create_conversation(user.id, req.message)
            past = [LLMMessage(role=h.role, content=h.content) for h in req.history]   # client er pathano history

        messages = past[-MAX_HISTORY:] + [LLMMessage(role="user", content=req.message)]
        await self.repo.add_message(conv.id, "user", req.message)

        # 2) Tool-calling loop: model tool chay -> amra chalai -> result model ke ferot dei -> final answer
        used: list[ToolCallInfo] = []
        reply = ""
        for _ in range(MAX_TOOL_ROUNDS):
            response = await self.llm.chat(SYSTEM_PROMPT, messages, self.tools.specs())
            if not response.tool_calls:
                reply = response.text
                break
            messages.append(LLMMessage(role="assistant", content=response.text, tool_calls=response.tool_calls))
            for call in response.tool_calls:
                result = await self.tools.run(call.name, call.arguments)
                used.append(ToolCallInfo(name=call.name, arguments=call.arguments, result=result))
                messages.append(LLMMessage(role="tool", content=json.dumps(result, default=str),
                                           tool_call_id=call.id, name=call.name))
        else:
            # Round shesh, tool chhara ekbar final answer chai
            reply = (await self.llm.chat(SYSTEM_PROMPT, messages, [])).text

        reply = reply or "Sorry, I could not produce an answer. Please rephrase your question."
        await self.repo.add_message(conv.id, "assistant", reply,
                                    [{"name": t.name, "arguments": t.arguments} for t in used] or None)
        return ChatResponse(conversation_id=conv.id, reply=reply, tool_calls=used)

    async def list_conversations(self, user: User):
        return await self.repo.list_conversations(user.id)

    async def messages(self, user: User, conversation_id: int):
        if await self.repo.get_conversation(conversation_id, user.id) is None:
            raise NotFoundError("Conversation not found")
        return await self.repo.list_messages(conversation_id)
