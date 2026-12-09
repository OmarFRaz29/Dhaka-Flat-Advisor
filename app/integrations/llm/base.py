from dataclasses import dataclass, field
from typing import Literal, Optional, Protocol


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict            # JSON schema


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMMessage:
    role: Literal["user", "assistant", "tool"]
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)   # assistant message e
    tool_call_id: Optional[str] = None                          # tool message e
    name: Optional[str] = None                                  # tool message e (tool er naam)


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLMClient(Protocol):
    async def chat(self, system: str, messages: list[LLMMessage], tools: list[ToolSpec]) -> LLMResponse: ...
