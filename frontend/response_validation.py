from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

class Prediction(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    forecast_demand: float = Field(ge=0) # Прогноз спроса не может быть отрицательным

class Metadata(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    model_version: str = Field(min_length=1)
    latency_ms: float = Field(ge=0)
    timestamp_utc: datetime
    source: Literal["ml_model", "fallback_rule"]
    degraded: bool

class ApiResponse(BaseModel):
    trace_id: UUID
    sku_id: str = Field(min_length=1)
    prediction: Prediction
    metadata: Metadata