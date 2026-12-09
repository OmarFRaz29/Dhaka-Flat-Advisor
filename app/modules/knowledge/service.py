import re

from app.core.config import settings
from app.integrations.embeddings.base import EmbeddingClient
from app.modules.knowledge.models import KnowledgeChunk
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.schemas import ChunkHit, IngestResponse, SearchResponse

MAX_CHUNK_CHARS = 700


def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Paragraph dhore chunk kori; ekta chunk prai max_chars er moddhe. Heading porer paragraph er sathe thake."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        only_heading = current.startswith("#") and "\n" not in current
        if current and len(current) + len(para) + 2 > max_chars and not only_heading:
            chunks.append(current)
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        chunks.append(current)
    return chunks


class KnowledgeService:
    def __init__(self, repo: KnowledgeRepository, embedder: EmbeddingClient):
        self.repo, self.embedder = repo, embedder

    async def ingest(self, source: str, title: str, text: str) -> IngestResponse:
        pieces = chunk_text(text)
        vectors = await self.embedder.embed(pieces)
        chunks = [KnowledgeChunk(source=source, title=title, chunk_index=i, content=piece, embedding=vec)
                  for i, (piece, vec) in enumerate(zip(pieces, vectors))]
        await self.repo.replace_source(source, chunks)      # same source abar ingest hole replace
        return IngestResponse(source=source, chunks=len(chunks))

    async def search(self, query: str, top_k: int = 3) -> SearchResponse:
        [vec] = await self.embedder.embed([query], query=True)
        hits = await self.repo.search(vec, top_k)
        results = [ChunkHit(source=c.source, title=c.title, content=c.content, score=round(score, 3))
                   for c, score in hits if score >= settings.rag_min_score]
        return SearchResponse(found=bool(results), results=results)
