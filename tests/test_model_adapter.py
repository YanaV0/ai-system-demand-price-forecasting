import math
from pathlib import Path

import pytest

from src.schemas import ForecastRequest
from tests.common import PAYLOAD

pytestmark = pytest.mark.skipif(
    not (Path("models/model.joblib").exists() and Path("artifacts/preprocessor.joblib").exists()),
    reason="Артефакты модели не созданы",
)

def test_real_model_predicts_finite_value():
    from src.model_adapter import ModelAdapter

    value = ModelAdapter().predict_demand(ForecastRequest(**PAYLOAD))
    assert math.isfinite(value) and value >= 0