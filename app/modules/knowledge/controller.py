from fastapi import APIRouter, status

from app.modules.auth.dependencies import CurrentAdmin, CurrentUser
from app.modules.knowledge.dependencies import KnowledgeServiceDep
from app.modules.knowledge.schemas import IngestRequest, IngestResponse, SearchRequest, SearchResponse

router = APIRouter(prefix="/knowledge", tags=["knowledge (RAG)"])


@router.post("/search", response_model=SearchResponse)
async def search(data: SearchRequest, service: KnowledgeServiceDep, user: CurrentUser):
    return await service.search(data.query, data.top_k)


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_201_CREATED)
async def ingest(data: IngestRequest, service: KnowledgeServiceDep, admin: CurrentAdmin):
    return await service.ingest(data.source, data.title, data.text)
