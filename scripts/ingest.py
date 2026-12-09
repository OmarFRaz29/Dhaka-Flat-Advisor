"""data/knowledge/*.md ke chunk kore, embed kore, knowledge_chunks table e rakhe (RAG ingest).
Chalate: uv run python -m scripts.ingest"""
import asyncio
from pathlib import Path

from app.core.database import SessionLocal
from app.integrations.embeddings.factory import get_embedder
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.service import KnowledgeService

DOCS = Path(__file__).resolve().parent.parent / "data" / "knowledge"


async def run() -> None:
    async with SessionLocal() as session:
        service = KnowledgeService(KnowledgeRepository(session), get_embedder())
        for path in sorted(DOCS.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            first = text.strip().splitlines()[0].lstrip("# ").strip()
            result = await service.ingest(path.name, first, text)
            print(f"{path.name}: {result.chunks} chunks")


if __name__ == "__main__":
    asyncio.run(run())
