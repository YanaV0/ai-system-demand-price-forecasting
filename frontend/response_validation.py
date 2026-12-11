from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator
 

class Prediction(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    forecast_demand: float = Field(ge=0)
 
 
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
 
    @model_validator(mode="after")
    def check_consistency(self):
        m = self.metadata
        if m.source == "fallback_rule" and not m.degraded:
            raise ValueError("Резервный режим должен быть помечен degraded=true")
        if m.source == "ml_model" and m.degraded:
            raise ValueError("Результат модели не может быть помечен degraded=true")
        if m.timestamp_utc.tzinfo is None:
            raise ValueError("Время должно содержать часовой пояс")
        return self