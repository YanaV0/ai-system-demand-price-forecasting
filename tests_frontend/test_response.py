import copy
import pytest
from pydantic import ValidationError
from response_validation import ApiResponse
 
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
 
 
def changed(**path_values):
    body = copy.deepcopy(BODY)
    for path, value in path_values.items():
        keys = path.split("__")
        target = body
        for k in keys[:-1]:
            target = target[k]
        target[keys[-1]] = value
    return body
 
 
def test_valid_model_response():
    assert ApiResponse.model_validate(BODY).metadata.source == "ml_model"
 
 
def test_valid_fallback_response():
    body = changed(metadata__source="fallback_rule", metadata__price_source="fallback_rule", metadata__degraded=True)
    assert ApiResponse.model_validate(body).metadata.degraded is True
 
 
@pytest.mark.parametrize("body", [
    changed(metadata__degraded=True),                              # ml_model, но degraded
    changed(metadata__source="fallback_rule"),                     # fallback без degraded
    changed(prediction__forecast_demand=float("nan")),
    changed(prediction__forecast_demand=float("inf")),
    changed(prediction__forecast_demand=-1.0),
    changed(trace_id="not-a-uuid"),
    changed(metadata__timestamp_utc="2026-12-04T15:52:57"),        # без часового пояса
    changed(metadata__source="unknown"),
    changed(metadata__latency_ms=-5),
    changed(metadata__model_version=""),
    changed(sku_id=""),
])
def test_invalid_responses_are_rejected(body):
    with pytest.raises(ValidationError):
        ApiResponse.model_validate(body)
 
 
def test_missing_field_is_rejected():
    body = copy.deepcopy(BODY)
    del body["metadata"]
    with pytest.raises(ValidationError):
        ApiResponse.model_validate(body)