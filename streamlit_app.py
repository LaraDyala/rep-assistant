# streamlit_app.py – ПОКАЗ у браузері: бриф перед візитом для торгового представника.
# ДЗ8: дані беремо з API (api.py), а не з бази напряму.
#
# Запуск з кореня проєкту, у двох терміналах:
#   1)  fastapi dev api.py
#   2)  python -m streamlit run streamlit_app.py
import os

import httpx
import pandas as pd
import streamlit as st
from fastapi.testclient import TestClient

from app.brief import summarize

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Бриф перед візитом", page_icon="🧰")
st.title("🧰 Бриф перед візитом")


def connect_api():
    """Повертає (client, embedded).

    Сервер API запущено -> звертаємося до нього через httpx, embedded = False.
    Не запущено (наприклад, онлайн-версія на Streamlit Cloud) -> запускаємо те саме API
    всередині Streamlit через TestClient, embedded = True. Код запитів однаковий в обох випадках.
    """
    try:
        httpx.get(API_URL + "/api/health", timeout=1)
        return httpx.Client(base_url=API_URL, timeout=10), False
    except httpx.HTTPError:
        from api import api            # імпорт тут: потрібен лише без окремого сервера
        return TestClient(api, raise_server_exceptions=False), True


def api_get(path, **params):
    """GET до API. Код 4xx/5xx -> httpx.HTTPStatusError."""
    response = client.get(path, params=params)
    response.raise_for_status()
    return response.json()


client, embedded = connect_api()

# 1. КЛІЄНТИ. API не відповідає -> зрозуміле повідомлення замість traceback
try:
    clients = api_get("/api/clients")
except httpx.HTTPError as error:
    st.error(f"Не вдалося отримати дані з API: {error}")
    st.stop()

# 2. ФІЛЬТРИ в боковій панелі (на телефоні вона ховається під ☰ ліворуч угорі)
st.sidebar.header("Фільтри")
names = {c["client_id"]: c["name"] for c in clients}
client_id = st.sidebar.selectbox("Клієнт", list(names), format_func=names.get)
months = st.sidebar.select_slider("Період, місяців", options=[1, 3, 6, 12], value=3)

if embedded:
    st.sidebar.caption("API працює всередині застосунку. Нотатки – лише для читання.")
else:
    st.sidebar.caption(f"API: {API_URL}")

# 3. КЛІЄНТ і БРИФ – найважливіше, першим і великим шрифтом
client_info = api_get(f"/api/clients/{client_id}")
st.subheader(f"{client_info['name']} · {client_info['city']}")

for line in api_get(f"/api/clients/{client_id}/brief")["lines"]:
    st.markdown(f"#### {line}")

# 4. НОТАТКИ ПІСЛЯ ВІЗИТУ: читати, додати, позначити виконаною, видалити
st.markdown("##### 📝 Нотатки")
for note in api_get(f"/api/clients/{client_id}/notes"):
    col_text, col_del = st.columns([6, 1])
    done = col_text.checkbox(
        f"{note['date']} · {note['text']}",
        value=note["done"],
        key=f"done_{note['id']}",
        disabled=embedded,
    )
    if done != note["done"]:                                   # галочку змінили -> PATCH
        client.patch(f"/api/notes/{note['id']}", json={"done": done})
        st.rerun()
    if col_del.button("✕", key=f"del_{note['id']}", disabled=embedded, help="Видалити"):
        client.delete(f"/api/notes/{note['id']}")
        st.rerun()

with st.form("new_note", clear_on_submit=True):
    text = st.text_input("Нова нотатка", max_chars=500, disabled=embedded)
    if st.form_submit_button("Додати", disabled=embedded):
        response = client.post(f"/api/clients/{client_id}/notes", json={"text": text})
        if response.status_code == 422:            # 422 – дані не пройшли перевірку Pydantic
            st.warning("Нотатка порожня – напишіть хоч кілька слів.")
        else:
            st.rerun()

# 5. ЦИФРИ за обраний період
rows = api_get(f"/api/clients/{client_id}/sales", months=months)
if not rows:
    st.warning(f"За останні {months} міс. замовлень немає. Оберіть довший період.")
    st.stop()

table = pd.DataFrame(rows)
table["date"] = pd.to_datetime(table["date"])                 # у JSON дата – текст
stats = summarize(table)
col1, col2, col3 = st.columns(3)
col1.metric("Обіг, грн", stats["turnover"])
col2.metric("Замовлень", stats["orders"])
col3.metric("Середнє замовлення, грн", stats["avg_order"])

# 6. ГРАФІК і ТАБЛИЦЯ
table["sum"] = table["qty"] * table["price"]
table["month"] = table["date"].dt.strftime("%Y-%m")

st.caption("Обіг по місяцях, грн")
st.bar_chart(table.groupby("month")["sum"].sum())

with st.expander("Детальніше: усі рядки замовлень"):
    st.dataframe(
        table[["date", "order_id", "code", "name", "qty", "price", "sum"]],
        hide_index=True,
    )
