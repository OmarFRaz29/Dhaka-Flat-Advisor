from typing import Annotated

from fastapi import Depends

from app.core.database import SessionDep
from app.integrations.embeddings.factory import get_embedder
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.service import KnowledgeService


def get_knowledge_service(session: SessionDep) -> KnowledgeService:
    return KnowledgeService(KnowledgeRepository(session), get_embedder())


KnowledgeServiceDep = Annotated[KnowledgeService, Depends(get_knowledge_service)]
