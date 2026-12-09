import math

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.knowledge.models import KnowledgeChunk


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class KnowledgeRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def replace_source(self, source: str, chunks: list[KnowledgeChunk]) -> None:
        await self.session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.source == source))
        self.session.add_all(chunks)
        await self.session.commit()

    async def search(self, query_vec: list[float], top_k: int) -> list[tuple[KnowledgeChunk, float]]:
        dialect = self.session.get_bind().dialect.name
        if dialect == "postgresql":
            # pgvector: <=> = cosine distance, tai score = 1 - distance
            literal = "[" + ",".join(f"{x:.6f}" for x in query_vec) + "]"
            sql = text("SELECT id, 1 - (embedding <=> CAST(:q AS vector)) AS score FROM knowledge_chunks "
                       "ORDER BY embedding <=> CAST(:q AS vector) LIMIT :k")
            rows = (await self.session.execute(sql, {"q": literal, "k": top_k})).all()
            chunks = {c.id: c for c in (await self.session.scalars(
                select(KnowledgeChunk).where(KnowledgeChunk.id.in_([r[0] for r in rows])))).all()}
            return [(chunks[r[0]], float(r[1])) for r in rows if r[0] in chunks]
        # SQLite (local dev): Python e cosine similarity
        all_chunks = (await self.session.scalars(select(KnowledgeChunk))).all()
        scored = sorted(((c, _cosine(query_vec, c.embedding)) for c in all_chunks), key=lambda x: -x[1])
        return scored[:top_k]

    async def count(self) -> int:
        return len((await self.session.scalars(select(KnowledgeChunk.id))).all())
