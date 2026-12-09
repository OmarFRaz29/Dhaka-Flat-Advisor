from pathlib import Path
from typing import Optional

import joblib
import pandas as pd

from app.core.config import settings
from app.core.errors import NotFoundError
from app.modules.flats.repository import FlatRepository
from app.modules.predictions.schemas import PricePredictionRequest, PricePredictionResponse

CATEGORICAL = ["location", "status", "facing"]
NUMERIC = ["size_sqft", "bedrooms", "bathrooms", "floor", "lift", "parking"]
FEATURES = CATEGORICAL + NUMERIC

_bundle_cache: dict = {}


def load_bundle() -> Optional[dict]:
    path = Path(settings.model_path)
    if not path.exists():
        return None
    mtime = path.stat().st_mtime
    if _bundle_cache.get("mtime") != mtime:      # model abar train hole auto reload
        _bundle_cache.update(mtime=mtime, bundle=joblib.load(path))
    return _bundle_cache["bundle"]


def default_bedrooms(size_sqft: int) -> int:
    return 2 if size_sqft < 1500 else 3 if size_sqft < 2300 else 4


class PredictionService:
    def __init__(self, flats: FlatRepository):
        self.flats = flats

    async def predict(self, req: PricePredictionRequest) -> PricePredictionResponse:
        known = await self.flats.distinct_locations()
        match = next((loc for loc in known if loc.lower() == req.location.strip().lower()), None)
        if match is None:
            raise NotFoundError(f"No data for location '{req.location}'. Available: {', '.join(known)}")

        beds = req.bedrooms or default_bedrooms(req.size_sqft)
        assumptions = {}
        values = {"location": match, "size_sqft": req.size_sqft, "bedrooms": beds,
                  "bathrooms": req.bathrooms or beds, "floor": req.floor, "facing": req.facing,
                  "status": req.status, "lift": req.lift, "parking": req.parking}
        defaults = {"floor": 6, "facing": "South", "status": "Complete", "lift": True, "parking": True}
        if req.bedrooms is None:
            assumptions["bedrooms"] = beds
        if req.bathrooms is None:
            assumptions["bathrooms"] = values["bathrooms"]
        for key, default in defaults.items():
            if values[key] is None:
                values[key] = default
                assumptions[key] = default

        bundle = load_bundle()
        if bundle:
            row = pd.DataFrame([{**values, "lift": int(values["lift"]), "parking": int(values["parking"])}])[FEATURES]
            low, mid, high = sorted(float(bundle["pipelines"][k].predict(row)[0]) for k in ("low", "mid", "high"))
            method = "ml_quantile_model"
        else:
            # Model train kora nai: area r average price/sqft diye mota-muti estimate
            stats = (await self.flats.area_stats(match))[0]
            mid = stats["avg_price_per_sqft"] * req.size_sqft
            low, high, method = mid * 0.88, mid * 1.12, "area_average_fallback"

        return PricePredictionResponse(
            location=match, size_sqft=req.size_sqft, low_bdt=round(low, -4), estimate_bdt=round(mid, -4),
            high_bdt=round(high, -4), method=method, assumptions=assumptions,
            note="Estimate trained on the project's sample dataset, not live market prices. "
                 "Verify with a real valuation before any purchase.")
