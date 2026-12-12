import os

import requests

BASE = "http://localhost:8000"
HEADERS = {"Authorization": f"Bearer {os.environ.get('APP_DEMO_TOKEN', '')}"}
PAYLOAD = {"sku_id": "SKU_0001", "date": "2025-03-15", "price": 799.0,
           "promo": False, "stock_qty": 120, "lag_7": 40, "roll_mean_7": 38.5}

def test_container_health():
    assert requests.get(f"{BASE}/health").json() == {"status": "ok"}

def test_container_ready():
    r = requests.get(f"{BASE}/ready")
    assert r.status_code == 200
    assert r.json()["model_loaded"] is True

def test_container_predict_uses_real_model():
    r = requests.post(f"{BASE}/api/v1/predict", json=PAYLOAD, headers=HEADERS)
    assert r.status_code == 200
    body = r.json()
    assert body["metadata"]["source"] == "ml_model"
    assert body["prediction"]["forecast_demand"] >= 0
    assert body["metadata"]["price_source"] == "ml_model"
    assert body["prediction"]["forecast_price"] > 0

def test_container_requires_token():
    assert requests.post(f"{BASE}/api/v1/predict", json=PAYLOAD).status_code == 401

def test_container_validation_error():
    r = requests.post(f"{BASE}/api/v1/predict", json={**PAYLOAD, "price": -5}, headers=HEADERS)
    assert r.status_code == 422