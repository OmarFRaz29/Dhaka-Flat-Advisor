from typing import Annotated

from fastapi import Depends

from app.core.database import SessionDep
from app.modules.flats.repository import FlatRepository
from app.modules.flats.service import FlatService


def get_flat_service(session: SessionDep) -> FlatService:
    return FlatService(FlatRepository(session))


FlatServiceDep = Annotated[FlatService, Depends(get_flat_service)]
