from typing import Optional

from app.core.errors import NotFoundError
from app.modules.flats.models import Flat
from app.modules.flats.repository import FlatRepository
from app.modules.flats.schemas import FlatCreate, FlatFilterParams, FlatList, FlatUpdate


class FlatService:
    def __init__(self, repo: FlatRepository):
        self.repo = repo

    async def list_flats(self, filters: FlatFilterParams) -> FlatList:
        items, total = await self.repo.find(filters)
        return FlatList(total=total, skip=filters.skip, limit=filters.limit, items=items)

    async def get(self, flat_id: int) -> Flat:
        flat = await self.repo.get(flat_id)
        if flat is None:
            raise NotFoundError("Flat not found")
        return flat

    async def create(self, data: FlatCreate, user_id: Optional[int]) -> Flat:
        return await self.repo.create(**data.model_dump(), created_by_id=user_id)

    async def replace(self, flat_id: int, data: FlatCreate) -> Flat:
        return await self.repo.update(await self.get(flat_id), data.model_dump())

    async def patch(self, flat_id: int, data: FlatUpdate) -> Flat:
        # exclude_unset: client jeta pathayni seta bad
        return await self.repo.update(await self.get(flat_id), data.model_dump(exclude_unset=True))

    async def delete(self, flat_id: int) -> None:
        await self.repo.delete(await self.get(flat_id))

    async def locations(self) -> list[str]:
        return await self.repo.distinct_locations()

    async def area_stats(self, location: Optional[str] = None) -> list[dict]:
        return await self.repo.area_stats(location)
