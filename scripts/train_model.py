"""Price prediction model train kore. 10th / 50th / 90th percentile (quantile regression), tai range dey.
Chalate: uv run python -m scripts.train_model"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from app.modules.predictions.service import CATEGORICAL, FEATURES, NUMERIC

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "dhaka_flats_dataset.csv"


def _pipeline(alpha: float) -> Pipeline:
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)],
                            remainder="passthrough")
    model = GradientBoostingRegressor(loss="quantile", alpha=alpha, n_estimators=250, max_depth=3,
                                      learning_rate=0.06, random_state=42)
    return Pipeline([("pre", pre), ("model", model)])


def train(csv_path: Path = CSV_PATH, out_path: Path | None = None) -> dict:
    from app.core.config import settings
    out_path = Path(out_path or settings.model_path)
    df = pd.read_csv(csv_path)
    df["lift"] = (df["lift"] == "Yes").astype(int)
    df["parking"] = (df["parking"] == "Yes").astype(int)
    X, y = df[FEATURES], df["price_bdt"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)

    pipelines = {name: _pipeline(alpha).fit(X_tr, y_tr) for name, alpha in
                 (("low", 0.10), ("mid", 0.50), ("high", 0.90))}
    low, mid, high = (pipelines[k].predict(X_te) for k in ("low", "mid", "high"))
    metrics = {
        "rows": len(df),
        "median_MAE_bdt": round(float(mean_absolute_error(y_te, mid))),
        "median_MAPE_pct": round(float(np.mean(np.abs(y_te - mid) / y_te) * 100), 1),
        "range_coverage_pct": round(float(np.mean((y_te >= low) & (y_te <= high)) * 100), 1),   # ~80 howa uchit
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipelines": pipelines, "metrics": metrics, "features": FEATURES}, out_path)
    return metrics


if __name__ == "__main__":
    print(train())
