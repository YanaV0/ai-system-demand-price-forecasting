from datetime import date as Date
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ForecastRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        json_schema_extra={"examples": [{
            "sku_id": "SKU_0001", "date": "2025-03-15", "price": 799.0,
            "promo": False, "stock_qty": 120, "lag_7": 40, "roll_mean_7": 38.5,
        }]},
    )

    sku_id: str = Field(..., pattern=r"^SKU_\d{4}$", description="Идентификатор товара, формат SKU_0001")
    date: Date = Field(..., description="Дата, на которую считается прогноз")
    price: float = Field(..., ge=0.01, le=1_000_000, description="Цена, руб.")
    promo: bool = Field(..., description="Участвует ли товар в акции")
    stock_qty: float = Field(..., ge=0, le=1_000_000, description="Остаток на складе, шт.")
    lag_7: float = Field(..., ge=0, le=1_000_000, description="Продажи 7 дней назад, шт.")
    roll_mean_7: float = Field(..., ge=0, le=1_000_000, description="Средние продажи за последние 7 дней, шт.")

class Prediction(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    forecast_demand: float = Field(ge=0, description="Оценка модели: прогноз спроса, шт.")
    forecast_price: float = Field(gt=0, description="Оценка модели: ожидаемая цена SKU на дату, руб.")

class Metadata(BaseModel):
    model_version: str = Field(description="Версия модели")
    latency_ms: float = Field(ge=0, description="Время расчёта внутри сервиса, мс")
    timestamp_utc: datetime = Field(description="Время ответа, UTC")
    source: Literal["ml_model", "fallback_rule"] = Field(description="Источник прогноза спроса")
    price_source: Literal["ml_model", "fallback_rule"] = Field(description="Источник прогноза цены")
    degraded: bool = Field(description="True, если хотя бы один результат получен по резервному правилу")

class PredictionOutput(BaseModel):
    trace_id: UUID = Field(description="Идентификатор обращения (UUID4)")
    sku_id: str
    prediction: Prediction
    metadata: Metadata