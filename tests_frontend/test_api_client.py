import copy
import pytest
import requests
from api_client import ApiClientError, request_prediction
 
PAYLOAD = {
    "sku_id": "SKU_0001", "date": "2025-03-15", "price": 799.0,
    "promo": False, "stock_qty": 120.0, "lag_7": 40.0, "roll_mean_7": 38.5,
}
 
BODY = {
    "trace_id": "5c9d4220-f74d-4bd2-9540-1b6a8c1b9c74",
    "sku_id": "SKU_0001",
    "prediction": {"forecast_demand": 42.41, "forecast_price": 812.5},
    "metadata": {
        "model_version": "test-only", "latency_ms": 20.6,
        "timestamp_utc": "2026-12-04T15:52:57Z",
        "source": "ml_model", "price_source": "ml_model", "degraded": False,
    },
}
 
 
class Response:
    def __init__(self, code=200, body=None, headers=None, json_error=False):
        self.status_code = code
        self.body = body
        self.headers = headers or {}
        self.json_error = json_error
 
    def json(self):
        if self.json_error:
            raise ValueError("not json")
        return self.body
 
 
def patch_post(monkeypatch, response):
    monkeypatch.setattr(requests, "post", lambda *a, **k: response)
 
 
def test_success(monkeypatch):
    patch_post(monkeypatch, Response(body=BODY))
    r = request_prediction("http://test", "local-test-only", PAYLOAD)
    assert r.metadata.source == "ml_model"
    assert r.prediction.forecast_demand == 42.41
    assert r.sku_id == "SKU_0001"
 
 
def test_fallback_response(monkeypatch):
    body = copy.deepcopy(BODY)
    body["metadata"].update(source="fallback_rule", price_source="fallback_rule", degraded=True)
    patch_post(monkeypatch, Response(body=body))
    r = request_prediction("http://test", "local-test-only", PAYLOAD)
    assert r.metadata.source == "fallback_rule"
    assert r.metadata.degraded is True
 
 
@pytest.mark.parametrize("code", [401, 403, 422, 429, 503, 500])
def test_http_error(monkeypatch, code):
    patch_post(monkeypatch, Response(code, headers={"Retry-After": "7"}))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-only", PAYLOAD)
    assert info.value.code == str(code)
    if code == 429:
        assert info.value.retry_after == "7"
    else:
        assert info.value.retry_after is None
 
 
def test_timeout(monkeypatch):
    def fail(*a, **k):
        raise requests.Timeout()
    monkeypatch.setattr(requests, "post", fail)
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-only", PAYLOAD)
    assert info.value.code == "timeout"
 
 
def test_connection_error(monkeypatch):
    def fail(*a, **k):
        raise requests.ConnectionError("secret details")
    monkeypatch.setattr(requests, "post", fail)
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-only", PAYLOAD)
    assert info.value.code == "connection"
    assert "secret" not in info.value.message
 
 
def test_empty_token_does_not_send_request(monkeypatch):
    calls = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: calls.append(1))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "", PAYLOAD)
    assert info.value.code == "config"
    assert calls == []
 
 
def test_request_has_bearer_header_and_timeout(monkeypatch):
    seen = {}
 
    def fake_post(url, **kwargs):
        seen["url"] = url
        seen.update(kwargs)
        return Response(body=BODY)
 
    monkeypatch.setattr(requests, "post", fake_post)
    request_prediction("http://test/", "local-test-only", PAYLOAD)
    assert seen["url"] == "http://test/api/v1/predict"
    assert seen["headers"] == {"Authorization": "Bearer local-test-only"}
    assert seen["timeout"] == (3, 10)
 
 
def test_no_automatic_retry(monkeypatch):
    calls = []
 
    def fake_post(*a, **k):
        calls.append(1)
        return Response(503)
 
    monkeypatch.setattr(requests, "post", fake_post)
    with pytest.raises(ApiClientError):
        request_prediction("http://test", "local-test-only", PAYLOAD)
    assert len(calls) == 1
 
 
def test_broken_json(monkeypatch):
    patch_post(monkeypatch, Response(json_error=True))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-only", PAYLOAD)
    assert info.value.code == "contract"
 
 
def test_broken_contract(monkeypatch):
    patch_post(monkeypatch, Response(body={"unexpected": True}))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-only", PAYLOAD)
    assert info.value.code == "contract"
 
 
def test_wrong_sku(monkeypatch):
    body = copy.deepcopy(BODY)
    body["sku_id"] = "SKU_9999"
    patch_post(monkeypatch, Response(body=body))
    with pytest.raises(ApiClientError) as info:
        request_prediction("http://test", "local-test-only", PAYLOAD)
    assert info.value.code == "contract"
    assert "другому товару" in info.value.message
