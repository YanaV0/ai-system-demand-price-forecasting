import json
import logging

import pytest
from fastapi.testclient import TestClient

import src.api as api_module
from src.api import app
from src.logger import JSONFormatter
from src.schemas import PredictionOutput
from src.security import Client, verify_token
from tests.common import HEADERS, PAYLOAD, URL, FakeModel


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_ready_ok(monkeypatch):
    monkeypatch.setattr(api_module, "ModelAdapter", FakeModel)
    with TestClient(app) as c:
        r = c.get("/ready")
    assert r.status_code == 200
    assert r.json()["model_loaded"] is True

def test_ready_503_when_model_failed(monkeypatch):
    class Boom:
        def __init__(self):
            raise RuntimeError("нет артефакта")

    monkeypatch.setattr(api_module, "ModelAdapter", Boom)
    with TestClient(app) as c:
        assert c.get("/ready").status_code == 503
        assert c.get("/health").status_code == 200

def test_success_matches_contract(client):
    r = client.post(URL, json=PAYLOAD, headers=HEADERS)
    assert r.status_code == 200
    body = r.json()
    PredictionOutput.model_validate(body)
    assert body["prediction"]["forecast_demand"] == 42.0
    assert body["prediction"]["forecast_price"] == 800.0
    assert body["metadata"]["price_source"] == "ml_model"
    assert body["metadata"]["source"] == "ml_model"
    assert body["metadata"]["degraded"] is False
    assert body["metadata"]["model_version"] == "test-only"

def test_trace_id_is_new_for_each_request(client):
    a = client.post(URL, json=PAYLOAD, headers=HEADERS).json()["trace_id"]
    b = client.post(URL, json=PAYLOAD, headers=HEADERS).json()["trace_id"]
    assert a != b

def test_no_token_401(client):
    r = client.post(URL, json=PAYLOAD)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"

def test_wrong_token_401(client):
    r = client.post(URL, json=PAYLOAD, headers={"Authorization": "Bearer wrong"})
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"

def test_forbidden_403(client):
    app.dependency_overrides[verify_token] = lambda: Client("readonly", can_predict=False)
    r = client.post(URL, json=PAYLOAD, headers=HEADERS)
    assert r.status_code == 403

def test_token_not_configured_503(client, monkeypatch):
    monkeypatch.delenv("APP_DEMO_TOKEN")
    r = client.post(URL, json=PAYLOAD, headers=HEADERS)
    assert r.status_code == 503

@pytest.mark.parametrize("change", [
    {"price": "bad"},
    {"price": -5},
    {"price": 0},
    {"sku_id": "BAD"},
    {"stock_qty": -1},
    {"promo": "maybe"},
    {"date": "not-a-date"},
    {"unknown_field": 1},
])
def test_invalid_input_422(client, change):
    r = client.post(URL, json={**PAYLOAD, **change}, headers=HEADERS)
    assert r.status_code == 422

@pytest.mark.parametrize("missing", list(PAYLOAD))
def test_missing_field_422(client, missing):
    body = {k: v for k, v in PAYLOAD.items() if k != missing}
    r = client.post(URL, json=body, headers=HEADERS)
    assert r.status_code == 422

def test_nan_rejected_422(client):
    raw = '{"sku_id": "SKU_0001", "date": "2025-03-15", "price": NaN, "promo": false, "stock_qty": 120, "lag_7": 40, "roll_mean_7": 38.5}'
    r = client.post(URL, content=raw, headers={**HEADERS, "Content-Type": "application/json"})
    assert r.status_code == 422

def test_rate_limit_429(client):
    for _ in range(3):
        assert client.post(URL, json=PAYLOAD, headers=HEADERS).status_code == 200
    r = client.post(URL, json=PAYLOAD, headers=HEADERS)
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) >= 1

def test_json_formatter_outputs_valid_json():
    rec = logging.LogRecord("t", logging.INFO, "", 0, "msg", (), None)
    rec.extra_data = {"trace_id": "abc"}
    parsed = json.loads(JSONFormatter().format(rec))
    assert parsed["trace_id"] == "abc" and parsed["level"] == "INFO"