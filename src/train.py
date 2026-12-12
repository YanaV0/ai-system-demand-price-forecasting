import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestRegressor

from price_model import PRICE_FEATURES, PRICE_TARGET, baseline_prediction, build_price_model, price_metrics

with open("params.yaml", "r") as f:
    all_params = yaml.safe_load(f)
params = all_params["train"]
price_params = all_params["train_price"]

train = pd.read_parquet("data/processed/train.parquet")
test = pd.read_parquet("data/processed/test.parquet")
X_tr, y_tr = train.drop(columns="units_sold"), train["units_sold"]
X_te, y_te = test.drop(columns="units_sold"), test["units_sold"]

model = RandomForestRegressor(**params, n_jobs=-1).fit(X_tr, y_tr)
pred = model.predict(X_te)

wape = float(np.abs(y_te - pred).sum() / y_te.sum())
rmse = float(np.sqrt(np.mean((y_te - pred) ** 2)))
mask = y_te > 0
mape = float(np.mean(np.abs((y_te[mask] - pred[mask]) / y_te[mask])))

# Модель цены
p_train = pd.read_parquet("data/processed/price_train.parquet")
p_test = pd.read_parquet("data/processed/price_test.parquet")
price_model = build_price_model(price_params).fit(p_train[PRICE_FEATURES], p_train[PRICE_TARGET])
pm = price_metrics(p_test[PRICE_TARGET], price_model.predict(p_test[PRICE_FEATURES]))
pb = price_metrics(p_test[PRICE_TARGET], baseline_prediction(p_train, p_test))

Path("models").mkdir(exist_ok=True)
Path("reports").mkdir(exist_ok=True)
joblib.dump(model, "models/model.joblib")
joblib.dump(price_model, "models/price_model.joblib")
Path("reports/metrics.json").write_text(json.dumps({
    "wape": wape, "mape": mape, "rmse": rmse,
    "price_wape": pm["wape"], "price_mape": pm["mape"], "price_rmse": pm["rmse"],
    "price_baseline_mape": pb["mape"],
}, indent=2))
print("WAPE:", round(wape, 3), "MAPE:", round(mape, 3), "RMSE:", round(rmse, 3))
print("Цена: WAPE:", round(pm["wape"], 4), "MAPE:", round(pm["mape"], 4),
      "RMSE:", round(pm["rmse"], 2), "| база MAPE:", round(pb["mape"], 4))