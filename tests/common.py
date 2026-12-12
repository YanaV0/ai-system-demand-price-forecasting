TOKEN = "local-test-only"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
PAYLOAD = {"sku_id": "SKU_0001", "date": "2025-03-15", "price": 799.0,
           "promo": False, "stock_qty": 120, "lag_7": 40, "roll_mean_7": 38.5}
URL = "/api/v1/predict"

class FakeModel:
    """Тестовая замена: только для модульных тестов API."""
    version = "test-only"

    def predict_demand(self, req):
        return 42.0
        
    def predict_price(self, req):
        return 800.0