import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

PRICE_FEATURES = ["sku_id", "promo", "day_of_week", "month"]
PRICE_TARGET = "price"

def build_price_model(params: dict) -> Pipeline:
    prep = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["sku_id"])],
        remainder="passthrough",
    )
    return Pipeline([("prep", prep), ("rf", RandomForestRegressor(**params, n_jobs=-1))])

def price_metrics(y_true, pred) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    pred = np.asarray(pred, dtype=float)
    return {
        "wape": float(np.abs(y_true - pred).sum() / y_true.sum()),
        "mape": float(np.mean(np.abs((y_true - pred) / y_true))),
        "rmse": float(np.sqrt(np.mean((y_true - pred) ** 2))),
    }

def baseline_prediction(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    """Наивная база: средняя цена SKU в обучающей выборке."""
    mean_price = train.groupby("sku_id")[PRICE_TARGET].mean()
    return test["sku_id"].map(mean_price).to_numpy()