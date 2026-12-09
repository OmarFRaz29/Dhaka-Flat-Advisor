from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.modules.flats.schemas import Facing, Status


class PricePredictionRequest(BaseModel):
    location: str = Field(min_length=2, max_length=80)
    size_sqft: int = Field(ge=300, le=10000)
    bedrooms: Optional[int] = Field(None, ge=1, le=10)
    bathrooms: Optional[int] = Field(None, ge=1, le=10)
    floor: Optional[int] = Field(None, ge=0, le=100)
    facing: Optional[Facing] = None
    status: Optional[Status] = None
    lift: Optional[bool] = None
    parking: Optional[bool] = None


class PricePredictionResponse(BaseModel):
    location: str
    size_sqft: int
    low_bdt: int            # ~10th percentile
    estimate_bdt: int       # median
    high_bdt: int           # ~90th percentile
    method: Literal["ml_quantile_model", "area_average_fallback"]
    assumptions: dict       # user jeta dey nai, amra jeta dhore nisi
    note: str
