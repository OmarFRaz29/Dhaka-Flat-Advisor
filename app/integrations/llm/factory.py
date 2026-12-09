from app.core.config import settings
from app.integrations.llm.anthropic_client import AnthropicClient
from app.integrations.llm.base import LLMClient
from app.integrations.llm.mock_client import MockLLMClient
from app.integrations.llm.openai_client import OpenAICompatibleClient

GROQ_URL = "https://api.groq.com/openai/v1"
# Groq official docs (console.groq.com/docs/models): Llama 3.3 70B / 3.1 8B ekhon Enterprise-only.
# Free plan e gpt-oss model chole (30 req/min, 8K tokens/min, 200K tokens/day).
GROQ_DEFAULT_MODEL = "openai/gpt-oss-120b"


def get_llm() -> LLMClient:
    provider = settings.llm_provider
    if provider == "groq":
        model = settings.llm_model or GROQ_DEFAULT_MODEL
        # reasoning kom rakhi: free tier e token/minute kom (8K), tai
        extra = {"reasoning_effort": "low", "include_reasoning": False} if model.startswith("openai/gpt-oss") else {}
        return OpenAICompatibleClient(settings.llm_api_key or "", settings.llm_base_url or GROQ_URL, model,
                                      settings.llm_max_output_tokens, extra, name="Groq")
    if provider == "openai":
        return OpenAICompatibleClient(settings.llm_api_key or "", settings.llm_base_url or "https://api.openai.com/v1",
                                      settings.llm_model or "", settings.llm_max_output_tokens, name="LLM")
    if provider == "anthropic":
        return AnthropicClient(settings.llm_api_key or "", settings.llm_model or "claude-sonnet-5-5")
    return MockLLMClient()
