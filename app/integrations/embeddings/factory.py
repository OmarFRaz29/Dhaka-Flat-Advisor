from app.core.config import settings
from app.integrations.embeddings.base import EmbeddingClient
from app.integrations.embeddings.hash_embedder import HashEmbedder
from app.integrations.embeddings.openai_embedder import OpenAIEmbedder
from app.integrations.embeddings.tei_embedder import TEIEmbedder


def get_embedder() -> EmbeddingClient:
    if settings.embedding_provider == "tei":
        return TEIEmbedder(settings.embedding_tei_url)
    if settings.embedding_provider == "openai":
        return OpenAIEmbedder(settings.embedding_api_key or settings.llm_api_key or "",
                              settings.embedding_base_url, settings.embedding_model, settings.embedding_dim)
    return HashEmbedder(settings.embedding_dim)
