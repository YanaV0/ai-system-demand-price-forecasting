import math
from pathlib import Path

import pytest

from src.schemas import ForecastRequest
from tests.common import PAYLOAD

pytestmark = pytest.mark.skipif(
    not (Path("models/price_model.joblib").exists() and Path("artifacts/preprocessor.joblib").exists()
         and Path("models/model.joblib").exists()),
    reason="Артефакты модели цены не созданы",
)

def _price(**changes):
    from src.model_adapter import ModelAdapter

    return ModelAdapter().predict_price(ForecastRequest(**{**PAYLOAD, **changes}))

def test_price_forecast_is_positive_and_finite():
    value = _price()
    assert math.isfinite(value) and value > 0

def test_promo_lowers_expected_price():
    assert _price(promo=True) < _price(promo=False)