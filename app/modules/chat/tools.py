"""Agent er tool gulo. Chat (LLM) ar MCP server duijon-i ei class use kore, tai logic ek jaygay.
Proti tool real database / ML model / RAG e kaj kore."""
from typing import Any, Optional

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.integrations.embeddings.factory import get_embedder
from app.integrations.llm.base import ToolSpec
from app.modules.flats.repository import FlatRepository
from app.modules.flats.schemas import FlatFilterParams
from app.modules.flats.service import FlatService
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.service import KnowledgeService
from app.modules.predictions.schemas import PricePredictionRequest
from app.modules.predictions.service import PredictionService

TOOL_SPECS = [
    ToolSpec("search_flats",
             "Search the flat database. Returns how many flats match and the first few. Use for availability questions.",
             {"type": "object", "properties": {
                 "location": {"type": "string", "description": "Dhaka area, e.g. Gulshan, Mirpur"},
                 "min_size": {"type": "integer", "description": "minimum size in sqft"},
                 "max_size": {"type": "integer", "description": "maximum size in sqft"},
                 "bedrooms": {"type": "integer"},
                 "max_price": {"type": "integer", "description": "maximum price in BDT"},
                 "status": {"type": "string", "enum": ["Complete", "Under Construction"]}}}),
    ToolSpec("predict_price",
             "Estimate a fair price range (low / estimate / high, BDT) for a flat from area and size.",
             {"type": "object", "properties": {
                 "location": {"type": "string"}, "size_sqft": {"type": "integer"},
                 "bedrooms": {"type": "integer"}, "floor": {"type": "integer"},
                 "status": {"type": "string", "enum": ["Complete", "Under Construction"]}},
              "required": ["location", "size_sqft"]}),
    ToolSpec("area_stats",
             "Average flat price and price per sqft by area. Leave location empty for all areas.",
             {"type": "object", "properties": {"location": {"type": "string"}}}),
    ToolSpec("search_knowledge",
             "Search the flat-buying guide (documents, legal checks, hidden costs, under-construction risks). "
             "Returns found=false when nothing relevant exists.",
             {"type": "object", "properties": {"query": {"type": "string"}, "top_k": {"type": "integer"}},
              "required": ["query"]}),
]


class FlatAdvisorTools:
    def __init__(self, session: AsyncSession):
        flats_repo = FlatRepository(session)
        self.flats = FlatService(flats_repo)
        self.predictions = PredictionService(flats_repo)
        self.knowledge = KnowledgeService(KnowledgeRepository(session), get_embedder())

    def specs(self) -> list[ToolSpec]:
        return TOOL_SPECS

    async def search_flats(self, location: Optional[str] = None, min_size: Optional[int] = None,
                           max_size: Optional[int] = None, bedrooms: Optional[int] = None,
                           max_price: Optional[int] = None, status: Optional[str] = None) -> dict[str, Any]:
        filters = FlatFilterParams(location=location, min_size=min_size, max_size=max_size, bedrooms=bedrooms,
                                   max_price=max_price, status=status, sort_by="price_bdt", limit=5)
        page = await self.flats.list_flats(filters)
        return {"total": page.total,
                "showing": [{"id": f.id, "project_name": f.project_name, "builder_name": f.builder_name,
                             "location": f.location, "size_sqft": f.size_sqft, "bedrooms": f.bedrooms,
                             "floor": f.floor, "status": f.status, "price_bdt": f.price_bdt} for f in page.items]}

    async def predict_price(self, location: str, size_sqft: int, bedrooms: Optional[int] = None,
                            floor: Optional[int] = None, status: Optional[str] = None) -> dict[str, Any]:
        req = PricePredictionRequest(location=location, size_sqft=size_sqft, bedrooms=bedrooms,
                                     floor=floor, status=status)
        return (await self.predictions.predict(req)).model_dump()

    async def area_stats(self, location: Optional[str] = None) -> dict[str, Any]:
        return {"areas": await self.flats.area_stats(location)}

    async def search_knowledge(self, query: str, top_k: int = 3) -> dict[str, Any]:
        return (await self.knowledge.search(query, max(1, min(top_k, 5)))).model_dump()

    async def run(self, name: str, arguments: dict) -> dict[str, Any]:
        """Tool chalay. Error hole exception na, {"error": ...} return kore, jate model nijei bujhte pare."""
        if name not in {s.name for s in TOOL_SPECS}:
            return {"error": f"Unknown tool '{name}'"}
        try:
            return await getattr(self, name)(**arguments)
        except AppError as exc:
            return {"error": exc.message}
        except (ValidationError, TypeError) as exc:
            return {"error": f"Invalid arguments for {name}"}
