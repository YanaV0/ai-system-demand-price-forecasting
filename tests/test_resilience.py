import math

from src.api import app, get_model
from tests.common import HEADERS, PAYLOAD, URL


def _assert_fallback(r):
    assert r.status_code == 200
    body = r.json()
    assert body["metadata"]["source"] == "fallback_rule"
    assert body["metadata"]["degraded"] is True
    assert body["prediction"]["forecast_demand"] == PAYLOAD["roll_mean_7"]

def test_fallback_when_model_missing(client):
    app.dependency_overrides[get_model] = lambda: None
    _assert_fallback(client.post(URL, json=PAYLOAD, headers=HEADERS))

def test_fallback_when_model_raises(client):
    class Broken:
        version = "broken"

        def predict_demand(self, req):
            raise RuntimeError("boom")

    app.dependency_overrides[get_model] = lambda: Broken()
    _assert_fallback(client.post(URL, json=PAYLOAD, headers=HEADERS))

def test_fallback_when_model_returns_nan(client):
    class Nan:
        version = "nan"

        def predict_demand(self, req):
            return math.nan

    app.dependency_overrides[get_model] = lambda: Nan()
    _assert_fallback(client.post(URL, json=PAYLOAD, headers=HEADERS))
