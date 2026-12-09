from typing import Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Flat(Base):
    __tablename__ = "flats"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_name: Mapped[str] = mapped_column(String(120))
    builder_name: Mapped[str] = mapped_column(String(80), index=True)
    location: Mapped[str] = mapped_column(String(80), index=True)
    latitude: Mapped[float]
    longitude: Mapped[float]
    status: Mapped[str] = mapped_column(String(30), index=True)   # Complete / Under Construction
    handover_year: Mapped[int]
    size_sqft: Mapped[int] = mapped_column(index=True)
    bedrooms: Mapped[int]
    bathrooms: Mapped[int]
    balconies: Mapped[int]
    floor: Mapped[int]
    facing: Mapped[str] = mapped_column(String(10))
    lift: Mapped[bool]
    parking: Mapped[bool]
    price_bdt: Mapped[int] = mapped_column(index=True)
    created_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
