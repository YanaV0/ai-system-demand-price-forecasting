import os
import re
from datetime import date, datetime, timezone
from time import perf_counter
 
import pandas as pd
import streamlit as st
from api_client import ApiClientError, request_prediction
 
SKU_PATTERN = re.compile(r"^SKU_\d{4}$")
MAX_HISTORY = 100
 
st.set_page_config(page_title="Прогноз спроса и цен")
st.title("Прогноз спроса и цен")
st.caption("Учебная система. Не используется для автоматического управления.")
api_url = os.getenv("API_URL", "http://127.0.0.1:8000")
token = os.getenv("API_TOKEN", "")
 
st.session_state.setdefault("history", [])
 
with st.form("forecast_form"):
    st.subheader("Данные для прогноза")
    date_input = st.date_input("Дата", date.today())
    sku_id = st.text_input("Идентификатор SKU (формат SKU_0001)", value="SKU_0001", max_chars=8)
    price = st.number_input("Цена, руб.", min_value=0.01, max_value=1_000_000.0, value=799.0)
    promo = st.checkbox("Акция (promo)")
    stock_qty = st.number_input("Остаток на складе, шт.", min_value=0.0, max_value=1_000_000.0, value=120.0)
    lag_7 = st.number_input("lag_7: продажи 7 дней назад, шт.", min_value=0.0, max_value=1_000_000.0, value=40.0)
    roll_mean_7 = st.number_input("roll_mean_7: средние продажи за 7 дней, шт.",
                                  min_value=0.0, max_value=1_000_000.0, value=38.5)
    submitted = st.form_submit_button("Получить прогноз")
 
if submitted:
    sku_id = sku_id.strip().upper()
    if not SKU_PATTERN.match(sku_id):
        st.error("Идентификатор должен иметь формат SKU_0001 (SKU_ и четыре цифры).")
    else:
        payload = {
            "sku_id": sku_id,
            "date": date_input.isoformat(),
            "price": price,
            "promo": promo,
            "stock_qty": stock_qty,
            "lag_7": lag_7,
            "roll_mean_7": roll_mean_7,
        }
        row = {"requested_at": datetime.now(timezone.utc).isoformat(), **payload}
        started = perf_counter()
 
        try:
            with st.spinner("Выполняется расчет..."):
                result = request_prediction(api_url, token, payload)
        except ApiClientError as exc:
            st.error(exc.message)
            st.warning("Результат по этому обращению не сформирован.")
            if exc.retry_after:
                st.info(f"Рекомендация сервера (Retry-After): {exc.retry_after}")
            row.update(status="error", error_code=exc.code)
        else:
            p, m = result.prediction, result.metadata
            if m.degraded:
                st.warning("Резервный режим: часть результата получена без модели. Нужна дополнительная проверка.")
            else:
                st.success("Прогноз получен от модели.")
            demand_ok, price_ok = m.source == "ml_model", m.price_source == "ml_model"
            col_demand, col_price = st.columns(2)
            col_demand.metric(
                "Прогноз спроса, шт." if demand_ok else "Оценка резервного правила (не модель), шт.",
                f"{p.forecast_demand:.2f}")
            col_price.metric(
                "Прогноз цены, руб." if price_ok else "Резервная оценка (цена из запроса, не модель), руб.",
                f"{p.forecast_price:.2f}")
 
            st.write("Источник спроса:", m.source, "| Источник цены:", m.price_source, "| Версия модели:", m.model_version)
            st.write("ID обращения (trace_id):", str(result.trace_id))
            st.write("Время ответа сервера:", m.timestamp_utc.isoformat())
            st.write("Длительность на сервере, мс:", m.latency_ms)
 
            row.update(
                status="degraded" if m.degraded else "success",
                forecast_demand=p.forecast_demand,
                forecast_price=p.forecast_price,
                source=m.source,
                price_source=m.price_source,
                model_version=m.model_version,
                trace_id=str(result.trace_id),
                server_ms=m.latency_ms,
            )
        finally:
            row["client_ms"] = (perf_counter() - started) * 1000
            st.session_state["history"].append(row)
            st.session_state["history"] = st.session_state["history"][-MAX_HISTORY:]
 
st.subheader("История текущего сеанса (последние 100 обращений)")
if st.button("Очистить историю"):
    st.session_state["history"] = []
 
frame = pd.DataFrame(st.session_state["history"])
st.dataframe(frame)
 
if not frame.empty:
    st.download_button(
        "Скачать CSV",
        data=frame.to_csv(index=False).encode("utf-8-sig"),
        file_name="request_history.csv",
        mime="text/csv",
    )