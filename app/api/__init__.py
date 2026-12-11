from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

class PredictRequest(BaseModel):
    date: str
    lag_7: float
    price: float
    promo: bool
    roll_mean_7: float
    sku_id: str
    stock_qty: float

@router.post("/predict")
def predict(data: PredictRequest):
    # Искусственная проверка для демонстрации ошибки 422
    if data.sku_id == "bad":
        raise HTTPException(
            status_code=422, 
            detail="Сервер отклонил входные данные (проверьте формат SKU)"
        )
        
    # Успешный ответ
    return {
        "trace_id": "123e4567-e89b-12d3-a456-426614174000",
        "sku_id": data.sku_id,
        "prediction": {"forecast_demand": 42.41},
        "metadata": {
            "model_version": "v2.0.0",
            "latency_ms": 15.0,
            "timestamp_utc": "2026-12-10T10:00:00Z",
            "source": "ml_model",
            "degraded": False
        }
    }