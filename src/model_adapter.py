import math
from pathlib import Path

import joblib
import pandas as pd

MODEL_PATH = Path("models/model.joblib")
PREPROCESSOR_PATH = Path("artifacts/preprocessor.joblib")
PRICE_MODEL_PATH = Path("models/price_model.joblib")

FEATURE_COLUMNS = ["price", "stock_qty", "lag_7", "roll_mean_7",
                   "promo", "day_of_week", "month", "sku_id"]
PRICE_FEATURES = ["sku_id", "promo", "day_of_week", "month"]

class ModelAdapter:
    version = "v1.1.0"

    def __init__(self):
        self.preprocessor = joblib.load(PREPROCESSOR_PATH)
        self.model = joblib.load(MODEL_PATH)
        # Без модели цены сервис отдаёт цену по резервному правилу
        self.price_model = joblib.load(PRICE_MODEL_PATH) if PRICE_MODEL_PATH.exists() else None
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

    def predict_price(self, req) -> float:
        if self.price_model is None:
            raise RuntimeError("Модель цены не загружена")
        row = pd.DataFrame([{
            "sku_id": req.sku_id,
            "promo": int(req.promo),
            "day_of_week": req.date.weekday(),
            "month": req.date.month,
        }])[PRICE_FEATURES]
        value = float(self.price_model.predict(row)[0])
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Модель цены вернула некорректное значение")
        return value