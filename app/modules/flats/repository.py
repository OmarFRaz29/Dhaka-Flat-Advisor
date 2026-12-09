from typing import Optional, Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.flats.models import Flat
from app.modules.flats.schemas import FlatFilterParams


class FlatRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    def _apply_filters(self, query, f: FlatFilterParams):
        if f.location:
            query = query.where(func.lower(Flat.location) == f.location.lower())
        if f.builder:
            query = query.where(func.lower(Flat.builder_name) == f.builder.lower())
        if f.status:
            query = query.where(Flat.status == f.status)
        if f.bedrooms:
            query = query.where(Flat.bedrooms == f.bedrooms)
        if f.min_price is not None:
            query = query.where(Flat.price_bdt >= f.min_price)
        if f.max_price is not None:
            query = query.where(Flat.price_bdt <= f.max_price)
        if f.min_size is not None:
            query = query.where(Flat.size_sqft >= f.min_size)
        if f.max_size is not None:
            query = query.where(Flat.size_sqft <= f.max_size)
        if f.q:
            query = query.where(func.lower(Flat.project_name).contains(f.q.lower()))
        return query

    async def find(self, f: FlatFilterParams) -> tuple[Sequence[Flat], int]:
        query = self._apply_filters(select(Flat), f)
        total = await self.session.scalar(select(func.count()).select_from(query.subquery()))
        column = getattr(Flat, f.sort_by)
        query = query.order_by(column.desc() if f.order == "desc" else column.asc(), Flat.id)
        rows = (await self.session.scalars(query.offset(f.skip).limit(f.limit))).all()
        return rows, total or 0

    async def get(self, flat_id: int) -> Optional[Flat]:
        return await self.session.get(Flat, flat_id)

    async def create(self, **fields) -> Flat:
        flat = Flat(**fields)
        self.session.add(flat)
        await self.session.commit()
        await self.session.refresh(flat)
        return flat

    async def update(self, flat: Flat, fields: dict) -> Flat:
        for key, value in fields.items():
            setattr(flat, key, value)
        await self.session.commit()
        await self.session.refresh(flat)
        return flat

    async def delete(self, flat: Flat) -> None:
        await self.session.delete(flat)
        await self.session.commit()

    async def count(self) -> int:
        return await self.session.scalar(select(func.count(Flat.id))) or 0

    async def add_many(self, flats: list[Flat]) -> None:
        self.session.add_all(flats)
        await self.session.commit()

    async def distinct_locations(self) -> list[str]:
        return list((await self.session.scalars(select(Flat.location).distinct().order_by(Flat.location))).all())

    async def area_stats(self, location: Optional[str] = None) -> list[dict]:
        query = (select(Flat.location,
                        func.count(Flat.id),
                        func.avg(Flat.price_bdt),
                        func.avg(Flat.price_bdt * 1.0 / Flat.size_sqft))
                 .group_by(Flat.location).order_by(Flat.location))
        if location:
            query = query.where(func.lower(Flat.location) == location.lower())
        rows = (await self.session.execute(query)).all()
        return [{"location": r[0], "flats": r[1], "avg_price_bdt": round(r[2]),
                 "avg_price_per_sqft": round(r[3])} for r in rows]
