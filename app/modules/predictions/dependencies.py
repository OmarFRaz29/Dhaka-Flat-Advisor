from typing import Annotated

from fastapi import Depends

from app.core.database import SessionDep
from app.modules.flats.repository import FlatRepository
from app.modules.predictions.service import PredictionService


def get_prediction_service(session: SessionDep) -> PredictionService:
    return PredictionService(FlatRepository(session))


PredictionServiceDep = Annotated[PredictionService, Depends(get_prediction_service)]
