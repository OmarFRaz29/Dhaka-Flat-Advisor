from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.modules.auth.dependencies import CurrentAdmin, CurrentUser
from app.modules.flats.dependencies import FlatServiceDep
from app.modules.flats.schemas import (AreaStat, FlatCreate, FlatFilterParams, FlatList,
                                       FlatOut, FlatUpdate)

router = APIRouter(prefix="/flats", tags=["flats"])


# ---- READ: login kora jekono user ----
@router.get("", response_model=FlatList)
async def list_flats(filters: Annotated[FlatFilterParams, Query()], service: FlatServiceDep, user: CurrentUser):
    return await service.list_flats(filters)


@router.get("/meta/locations", response_model=list[str])
async def list_locations(service: FlatServiceDep, user: CurrentUser):
    return await service.locations()


@router.get("/meta/area-stats", response_model=list[AreaStat])
async def area_stats(service: FlatServiceDep, user: CurrentUser):
    return await service.area_stats()


@router.get("/{flat_id}", response_model=FlatOut)
async def get_flat(flat_id: int, service: FlatServiceDep, user: CurrentUser):
    return await service.get(flat_id)


# ---- WRITE: shudhu admin ----
@router.post("", response_model=FlatOut, status_code=status.HTTP_201_CREATED)
async def create_flat(data: FlatCreate, service: FlatServiceDep, admin: CurrentAdmin):
    return await service.create(data, admin.id)


@router.put("/{flat_id}", response_model=FlatOut)
async def replace_flat(flat_id: int, data: FlatCreate, service: FlatServiceDep, admin: CurrentAdmin):
    return await service.replace(flat_id, data)


@router.patch("/{flat_id}", response_model=FlatOut)
async def patch_flat(flat_id: int, data: FlatUpdate, service: FlatServiceDep, admin: CurrentAdmin):
    return await service.patch(flat_id, data)


@router.delete("/{flat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_flat(flat_id: int, service: FlatServiceDep, admin: CurrentAdmin):
    await service.delete(flat_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
