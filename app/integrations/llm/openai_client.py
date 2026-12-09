import json
from typing import Optional

import httpx

from app.core.errors import RateLimitError, UpstreamError
from app.integrations.llm.base import LLMMessage, LLMResponse, ToolCall, ToolSpec


class OpenAICompatibleClient:
    """Groq, OpenAI ar DeepSeek (shobai OpenAI-compatible /chat/completions) er jonno ek-i client."""

    def __init__(self, api_key: str, base_url: str, model: str, max_output_tokens: int = 800,
                 extra_body: Optional[dict] = None, name: str = "LLM"):
        self.api_key, self.base_url, self.model = api_key, base_url.rstrip("/"), model
        self.max_output_tokens, self.extra_body, self.name = max_output_tokens, extra_body or {}, name

    @staticmethod
    def _convert(system: str, messages: list[LLMMessage]) -> list[dict]:
        out: list[dict] = [{"role": "system", "content": system}]
        for m in messages:
            if m.role == "user":
                out.append({"role": "user", "content": m.content})
            elif m.role == "assistant":
                msg: dict = {"role": "assistant", "content": m.content or None}
                if m.tool_calls:
                    msg["tool_calls"] = [{"id": c.id, "type": "function",
                                          "function": {"name": c.name, "arguments": json.dumps(c.arguments)}}
                                         for c in m.tool_calls]
                out.append(msg)
            else:
                out.append({"role": "tool", "tool_call_id": m.tool_call_id, "content": m.content})
        return out

    async def chat(self, system: str, messages: list[LLMMessage], tools: list[ToolSpec]) -> LLMResponse:
        body = {"model": self.model, "messages": self._convert(system, messages),
                "max_completion_tokens": self.max_output_tokens, **self.extra_body}
        if tools:
            body["tools"] = [{"type": "function", "function": {
                "name": t.name, "description": t.description, "parameters": t.parameters}} for t in tools]
        response = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    response = await client.post(f"{self.base_url}/chat/completions", json=body,
                                                 headers={"Authorization": f"Bearer {self.api_key}"})
            except httpx.HTTPError as exc:
                raise UpstreamError() from exc
            if response.status_code == 429:           # free tier limit (Groq: 30 req/min, 8K tokens/min)
                wait = response.headers.get("retry-after")
                raise RateLimitError(f"The {self.name} free-tier limit was reached. "
                                     f"Please wait {wait + ' seconds' if wait else 'a minute'} and try again.")
            if response.status_code == 400 and "tool_use_failed" in response.text and attempt == 0:
                continue                              # model kokhono kokhono vul tool-call format dey: ekbar retry
            break
        if response is None or response.status_code >= 400:
            raise UpstreamError(f"The {self.name} service returned an error "
                                f"({response.status_code if response is not None else 'no response'})")
        message = response.json()["choices"][0]["message"]
        calls = []
        for c in message.get("tool_calls") or []:
            try:
                args = json.loads(c["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append(ToolCall(id=c["id"], name=c["function"]["name"], arguments=args))
        return LLMResponse(text=message.get("content") or "", tool_calls=calls)
