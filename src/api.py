import math
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import Depends, FastAPI, HTTPException, Request, Security

from src.limiter import MemoryRateLimiter
from src.logger import get_json_logger
from src.model_adapter import ModelAdapter
from src.schemas import ForecastRequest, Metadata, Prediction, PredictionOutput
from src.security import Client, require_predict

MODEL_VERSION = "v1.0.0"
logger = get_json_logger("forecast_api")

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = None
    app.state.limiter = MemoryRateLimiter(limit=60, window_seconds=60)
    try:
        app.state.model = ModelAdapter()  # модель и препроцессор грузятся один раз
    except Exception as exc:
        logger.error("Не удалось загрузить модель",
                     extra={"extra_data": {"error": str(exc)}})
    yield

app = FastAPI(
    title="Demand Forecast API", version=MODEL_VERSION,
    description="Учебный сервис прогноза спроса. Оценка модели — это прогноз спроса в штуках.",
    lifespan=lifespan,
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    safe_errors = []
    for error in exc.errors():
        err = dict(error)
        if "input" in err and isinstance(err["input"], float) and not math.isfinite(err["input"]):
            err["input"] = str(err["input"])  # превратит nan в строку "nan"
        safe_errors.append(err)
    
    return JSONResponse(status_code=422, content={"detail": safe_errors})

def get_model(request: Request):
    return request.app.state.model

def get_limiter(request: Request):
    return request.app.state.limiter

def admitted_client(
    client: Client = Security(require_predict),
    limiter: MemoryRateLimiter = Depends(get_limiter),
) -> Client:
    limiter.check(client.client_id)
    return client

@app.get("/health", tags=["Monitoring"])
def health():
    return {"status": "ok"}

@app.get("/ready", tags=["Monitoring"])
def ready():
    model = app.state.model
    if model is None:
        raise HTTPException(503, "Модель не готова")
    return {"status": "ready", "model_loaded": True, "model_version": model.version}

@app.post(
    "/api/v1/predict", tags=["Inference"], response_model=PredictionOutput,
    responses={
        401: {"description": "Нет или неверный токен"},
        403: {"description": "Действие запрещено"},
        429: {"description": "Превышена квота, см. заголовок Retry-After"},
        503: {"description": "Токен сервиса не настроен"},
    },
)
def predict(
    req: ForecastRequest,
    client: Client = Depends(admitted_client),
    model=Depends(get_model),
):
    trace_id = uuid4()
    started = perf_counter()
    source, degraded, error = "ml_model", False, None
    version = MODEL_VERSION
    try:
        if model is None:
            raise RuntimeError("Модель не загружена")
        demand = float(model.predict_demand(req))
        if not math.isfinite(demand) or demand < 0:
            raise ValueError("Некорректный результат модели")
        version = model.version
    except Exception as exc:
        # Явный резервный режим: наивный прогноз = среднее за 7 дней
        source, degraded, error = "fallback_rule", True, str(exc)
        demand = float(req.roll_mean_7)

    latency = round((perf_counter() - started) * 1000, 2)
    logger.info("inference", extra={"extra_data": {
        "trace_id": str(trace_id), "client_id": client.client_id,
        "sku_id": req.sku_id, "forecast_demand": round(demand, 2),
        "source": source, "degraded": degraded, "error": error,
        "model_version": version, "latency_ms": latency}})

    return PredictionOutput(
        trace_id=trace_id,
        sku_id=req.sku_id,
        prediction=Prediction(forecast_demand=round(demand, 2)),
        metadata=Metadata(
            model_version=version, latency_ms=latency,
            timestamp_utc=datetime.now(timezone.utc),
            source=source, degraded=degraded,
        ),
    )