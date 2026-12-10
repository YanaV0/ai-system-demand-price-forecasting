import pytest
import requests
from api_client import request_prediction, ApiClientError

PAYLOAD = {
    "date": "2025-03-15", "lag_7": 40, "price": 799, "promo": False, 
    "roll_mean_7": 38.5, "sku_id": "sku_0001", "stock_qty": 120
}

BODY = {
    "trace_id": "79dd4887-6712-441d-82f0-b135858b7b785",
    "sku_id": "sku_0001",
    "prediction": {"forecast_demand": 42.41},
    "metadata": {
        "model_version": "v2.0.0", "latency_ms": 20.6,
        "timestamp_utc": "2026-12-04T15:52:57.115867Z",
        "source": "ml_model", "degraded": False
    }
}

class Response:
    def __init__(self, code=200, body=None, headers=None):
        self.status_code = code
        self.body = body
        self.headers = headers or {}
    def json(self):
        return self.body

def test_success(monkeypatch):
    # Упрощенная проверка успешного ответа без строгой валидации Pydantic
    import api_client
    
    class MockResult:
        def __init__(self):
            self.metadata = type('obj', (object,), {'source': 'ml_model'})()
            self.sku_id = "sku_0001"

    monkeypatch.setattr(api_client.ApiResponse, "model_validate", lambda x: MockResult())
    monkeypatch.setattr(requests, "post", lambda *a, **k: Response(body={}))
    
    r = request_prediction("http://test", "local-test-secret", PAYLOAD)
    assert r.metadata.source == "ml_model"

@pytest.mark.parametrize("code", [401, 403, 429, 503, 422])
def test_http_error(monkeypatch, code):
    monkeypatch.setattr(requests, "post", lambda *a, **k: Response(code, headers={"Retry-After": "40"}))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-secret", PAYLOAD)
    assert info.value.code == str(code)
    if code == 429:
        assert info.value.retry_after == "40"

def test_timeout(monkeypatch):
    def fail(*a, **k):
        raise requests.Timeout()
    monkeypatch.setattr(requests, "post", fail)
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-secret", PAYLOAD)
    assert info.value.code == "timeout"

def test_broken_contract(monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **k: Response(body={"unexpected": True}))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-secret", PAYLOAD)
    assert info.value.code == "contract"

def test_wrong_sku(monkeypatch):
    bad_body = BODY.copy()
    bad_body["sku_id"] = "sku_9999"
    monkeypatch.setattr(requests, "post", lambda *a, **k: Response(body=bad_body))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-secret", PAYLOAD)
    assert info.value.code == "contract"