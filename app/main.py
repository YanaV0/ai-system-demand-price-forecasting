from fastapi import FastAPI
from app.api import router as api_router

app = FastAPI(title="Demand & Price Forecasting API", version="1.0.0")

# Вот здесь мы убрали .router
app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok"}