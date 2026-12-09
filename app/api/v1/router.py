from fastapi import APIRouter

from app.modules.auth.controller import router as auth_router
from app.modules.chat.controller import router as chat_router
from app.modules.flats.controller import router as flats_router
from app.modules.knowledge.controller import router as knowledge_router
from app.modules.predictions.controller import router as predictions_router

api_router = APIRouter(prefix="/api/v1")


@api_router.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}


api_router.include_router(auth_router)
api_router.include_router(flats_router)
api_router.include_router(predictions_router)
api_router.include_router(chat_router)
api_router.include_router(knowledge_router)
