# Архитектура интерфейса
 
Браузер пользователя → сервер Streamlit (`frontend/app.py`) → `frontend/api_client.py` (HTTP, таймаут, проверка ответа) → FastAPI (`src/api.py`) → проверка токена и лимит (`src/security.py`, `src/limiter.py`) → адаптер модели (`src/model_adapter.py`) → JSON → проверка клиентом (`frontend/response_validation.py`) → экран.
 
| Компонент | Ответственность |
|---|---|
| `app.py` | форма, состояния, история, CSV |
| `api_client.py` | запрос, таймауты, прикладные ошибки |
| `response_validation.py` | проверка контракта и согласованности ответа |
| `src/api.py` | HTTP-интерфейс, `trace_id`, резервный режим |
| `src/model_adapter.py` | единственное место, где загружены модель и препроцессор |
 
Токен задаётся переменными окружения (`API_TOKEN` у интерфейса, `APP_DEMO_TOKEN` у сервера). Модель во frontend не загружается.