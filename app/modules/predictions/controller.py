from fastapi import APIRouter

from app.modules.auth.dependencies import CurrentUser
from app.modules.predictions.dependencies import PredictionServiceDep
from app.modules.predictions.schemas import PricePredictionRequest, PricePredictionResponse

router = APIRouter(prefix="/predictions", tags=["price prediction"])


@router.post("/price", response_model=PricePredictionResponse)
async def predict_price(data: PricePredictionRequest, service: PredictionServiceDep, user: CurrentUser):
    return await service.predict(data)
