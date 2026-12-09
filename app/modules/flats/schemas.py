from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, computed_field

Status = Literal["Complete", "Under Construction"]
Facing = Literal["North", "South", "East", "West"]


class FlatBase(BaseModel):
    project_name: str = Field(min_length=2, max_length=120)
    builder_name: str = Field(min_length=2, max_length=80)
    location: str = Field(min_length=2, max_length=80)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    status: Status
    handover_year: int = Field(ge=1980, le=2100)
    size_sqft: int = Field(gt=0, le=20000)
    bedrooms: int = Field(ge=1, le=10)
    bathrooms: int = Field(ge=1, le=10)
    balconies: int = Field(ge=0, le=10)
    floor: int = Field(ge=0, le=100)
    facing: Facing
    lift: bool
    parking: bool
    price_bdt: int = Field(gt=0)


class FlatCreate(FlatBase):
    """POST / PUT body: shob field lagbe."""


class FlatUpdate(BaseModel):
    """PATCH body: jeta pathabe shudhu seta change hobe."""
    project_name: Optional[str] = Field(None, min_length=2, max_length=120)
    builder_name: Optional[str] = Field(None, min_length=2, max_length=80)
    location: Optional[str] = Field(None, min_length=2, max_length=80)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    status: Optional[Status] = None
    handover_year: Optional[int] = Field(None, ge=1980, le=2100)
    size_sqft: Optional[int] = Field(None, gt=0, le=20000)
    bedrooms: Optional[int] = Field(None, ge=1, le=10)
    bathrooms: Optional[int] = Field(None, ge=1, le=10)
    balconies: Optional[int] = Field(None, ge=0, le=10)
    floor: Optional[int] = Field(None, ge=0, le=100)
    facing: Optional[Facing] = None
    lift: Optional[bool] = None
    parking: Optional[bool] = None
    price_bdt: Optional[int] = Field(None, gt=0)


class FlatOut(FlatBase):
    id: int
    created_by_id: Optional[int] = None
    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def price_per_sqft(self) -> int:
        return round(self.price_bdt / self.size_sqft)


class FlatFilterParams(BaseModel):
    """Query parameters: /flats?location=Gulshan&min_size=1500&sort_by=price_bdt"""
    location: Optional[str] = None
    builder: Optional[str] = None
    status: Optional[Status] = None
    bedrooms: Optional[int] = Field(None, ge=1, le=10)
    min_price: Optional[int] = Field(None, ge=0)
    max_price: Optional[int] = Field(None, ge=0)
    min_size: Optional[int] = Field(None, ge=0)
    max_size: Optional[int] = Field(None, ge=0)
    q: Optional[str] = Field(None, max_length=80, description="project name e search")
    sort_by: Literal["id", "price_bdt", "size_sqft"] = "id"
    order: Literal["asc", "desc"] = "asc"
    skip: int = Field(0, ge=0)
    limit: int = Field(20, ge=1, le=100)


class FlatList(BaseModel):
    total: int      # filter er pore mot koyta match korse
    skip: int
    limit: int
    items: list[FlatOut]


class AreaStat(BaseModel):
    location: str
    flats: int
    avg_price_bdt: int
    avg_price_per_sqft: int
