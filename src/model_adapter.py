import math
from pathlib import Path

import joblib
import pandas as pd

MODEL_PATH = Path("models/model.joblib")
PREPROCESSOR_PATH = Path("artifacts/preprocessor.joblib")

# Порядок как при обучении (src/pipeline.py: NUM + PASS + CAT)
FEATURE_COLUMNS = ["price", "stock_qty", "lag_7", "roll_mean_7",
                   "promo", "day_of_week", "month", "sku_id"]

class ModelAdapter:
    version = "v1.0.0"

    def __init__(self):
        self.preprocessor = joblib.load(PREPROCESSOR_PATH)
        self.model = joblib.load(MODEL_PATH)
        self.feature_names = list(self.preprocessor.get_feature_names_out())
        trained_on = getattr(self.model, "feature_names_in_", None)
        if trained_on is not None and list(trained_on) != self.feature_names:
            raise RuntimeError("Признаки препроцессора не совпадают с признаками модели")

    def predict_demand(self, req) -> float:
        row = pd.DataFrame([{
            "price": req.price,
            "stock_qty": req.stock_qty,
            "lag_7": req.lag_7,
            "roll_mean_7": req.roll_mean_7,
            "promo": int(req.promo),
            "day_of_week": req.date.weekday(),
            "month": req.date.month,
            "sku_id": req.sku_id,
        }])[FEATURE_COLUMNS]
        features = pd.DataFrame(self.preprocessor.transform(row), columns=self.feature_names)
        value = float(self.model.predict(features)[0])
        if not math.isfinite(value):
            raise ValueError("Модель вернула нечисловое значение")
        return value