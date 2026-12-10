import os
from datetime import datetime, timezone
from time import perf_counter
import pandas as pd
import streamlit as st
from api_client import request_prediction, ApiClientError

st.set_page_config(page_title="Прогноз спроса и цен")
st.title("Прогноз спроса и цен")
st.caption("Учебная система. Не используется для автоматического управления.")

api_url = os.getenv("API_URL", "http://127.0.0.1:8000")
token = os.getenv("API_TOKEN", "")

st.session_state.setdefault("history", [])

with st.form("forecast_form"):
    st.subheader("Данные для прогноза")
    date_input = st.date_input("Дата", datetime.now())
    sku_id = st.text_input("Идентификатор SKU (например, sku_0001)", value="sku_0001")
    lag_7 = st.number_input("lag_7 (спрос за 7 дней)", min_value=0, value=40)
    price = st.number_input("Цена", min_value=0.0, value=799.0)
    promo = st.checkbox("Акция (promo)")
    roll_mean_7 = st.number_input("Скользящее среднее (roll_mean_7)", min_value=0.0, value=38.5)
    stock_qty = st.number_input("Остаток на складе", min_value=0, value=120)
    
    submitted = st.form_submit_button("Получить прогноз")

if submitted:
    sku_id = sku_id.strip()
    if not sku_id:
        st.error("Введите идентификатор SKU")
    else:
        payload = {
            "date": date_input.isoformat(),
            "lag_7": lag_7,
            "price": price,
            "promo": promo,
            "roll_mean_7": roll_mean_7,
            "sku_id": sku_id,
            "stock_qty": stock_qty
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
                st.info(f"Рекомендация Retry-After: {exc.retry_after} сек.")
            row.update(status="error", error_code=exc.code)
        else:
            p, m = result.prediction, result.metadata
            if m.degraded:
                st.warning("Резервный режим. Нужна дополнительная проверка.")
            else:
                st.success("Прогноз успешно получен!")
                
            st.metric("Прогноз спроса", f"{p.forecast_demand:.2f}")
            st.write("Источник:", m.source, "| Версия модели:", m.model_version)
            st.write("ID обращения (trace_id):", str(result.trace_id))
            st.write("Время ответа сервера:", m.timestamp_utc.isoformat())
            st.write("Длительность на сервере, мс:", m.latency_ms)
            
            row.update(
                status="degraded" if m.degraded else "success",
                forecast_demand=p.forecast_demand,
                source=m.source, 
                model_version=m.model_version,
                trace_id=str(result.trace_id), 
                server_ms=m.latency_ms
            )
        finally:
            row["client_ms"] = (perf_counter() - started) * 1000
            st.session_state["history"].append(row)

st.subheader("История текущего сеанса")
if st.button("Очистить историю"):
    st.session_state["history"] = []
    
frame = pd.DataFrame(st.session_state["history"])
st.dataframe(frame)

if not frame.empty:
    st.download_button(
        "Скачать CSV",
        data=frame.to_csv(index=False).encode("utf-8-sig"),
        file_name="request_history.csv", 
        mime="text/csv"
    )