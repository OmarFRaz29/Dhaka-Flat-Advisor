import httpx

from app.core.errors import UpstreamError
from app.integrations.llm.base import LLMMessage, LLMResponse, ToolCall, ToolSpec


class AnthropicClient:
    URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key: str, model: str):
        self.api_key, self.model = api_key, model

    @staticmethod
    def _convert(messages: list[LLMMessage]) -> list[dict]:
        out: list[dict] = []
        for m in messages:
            if m.role == "user":
                out.append({"role": "user", "content": m.content})
            elif m.role == "assistant":
                blocks = [{"type": "text", "text": m.content}] if m.content else []
                blocks += [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments}
                           for c in m.tool_calls]
                out.append({"role": "assistant", "content": blocks})
            else:  # tool result: ek sathe thaka tool result gulo ek user message e jay
                block = {"type": "tool_result", "tool_use_id": m.tool_call_id, "content": m.content}
                if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                    out[-1]["content"].append(block)
                else:
                    out.append({"role": "user", "content": [block]})
        return out

    async def chat(self, system: str, messages: list[LLMMessage], tools: list[ToolSpec]) -> LLMResponse:
        body = {"model": self.model, "max_tokens": 1024, "system": system, "messages": self._convert(messages)}
        if tools:
            body["tools"] = [{"name": t.name, "description": t.description, "input_schema": t.parameters}
                             for t in tools]
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                r = await client.post(self.URL, json=body, headers={
                    "x-api-key": self.api_key, "anthropic-version": "2023-06-01"})
                r.raise_for_status()
        except httpx.HTTPError as exc:
            raise UpstreamError() from exc
        text, calls = "", []
        for block in r.json().get("content", []):
            if block["type"] == "text":
                text += block["text"]
            elif block["type"] == "tool_use":
                calls.append(ToolCall(id=block["id"], name=block["name"], arguments=block["input"]))
        return LLMResponse(text=text, tool_calls=calls)
