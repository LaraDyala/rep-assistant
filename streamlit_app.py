# streamlit_app.py – ПОКАЗ у браузері: бриф перед візитом для торгового представника.
# Запуск з кореня проєкту:  python -m streamlit run streamlit_app.py
import streamlit as st

from app import config
from app.brief import filter_sales, make_brief, summarize
from app.data_loader import load_all
from app.exceptions import ReportError

st.set_page_config(page_title="Бриф перед візитом", page_icon="🧰")
st.title("🧰 Бриф перед візитом")

# 1. ДАНІ. Проблема з файлами -> зрозуміле повідомлення замість traceback
try:
    sales, warnings, products, clients = load_all(
        config.SALES_FILE, config.PRODUCTS_FILE, config.CLIENTS_FILE
    )
except ReportError as error:
    st.error(f"Не вдалося завантажити дані: {error}")
    st.stop()

today = sales["date"].max()   # дані вигадані: «сьогодні» = дата останнього продажу

# 2. ФІЛЬТРИ в боковій панелі (на телефоні вона ховається під ☰ ліворуч угорі)
st.sidebar.header("Фільтри")
names = dict(zip(clients["client_id"], clients["name"]))
client_id = st.sidebar.selectbox("Клієнт", clients["client_id"], format_func=names.get)
months = st.sidebar.select_slider("Період, місяців", options=[1, 3, 6, 12], value=3)

if warnings:
    with st.sidebar.expander(f"⚠️ Пропущено рядків у даних: {len(warnings)}"):
        for w in warnings:
            st.write(w)

# 3. КЛІЄНТ: уся історія – для брифу, обраний період – для цифр
client = clients[clients["client_id"] == client_id].iloc[0]
client_sales = sales[sales["client_id"] == client_id]
period_sales = filter_sales(sales, client_id, months, today)

st.subheader(f"{client['name']} · {client['city']}")

# 4. БРИФ – найважливіше, першим і великим шрифтом
for line in make_brief(client["overdue_days"], client_sales, products, today):
    st.markdown(f"#### {line}")

# 5. ЦИФРИ за обраний період
if period_sales.empty:
    st.warning(f"За останні {months} міс. замовлень немає. Оберіть довший період.")
    st.stop()

stats = summarize(period_sales)
col1, col2, col3 = st.columns(3)
col1.metric("Обіг, грн", stats["turnover"])
col2.metric("Замовлень", stats["orders"])
col3.metric("Середнє замовлення, грн", stats["avg_order"])

# 6. ГРАФІК і ТАБЛИЦЯ
table = period_sales.merge(products[["code", "name"]], on="code", how="left")
table["sum"] = table["qty"] * table["price"]
table["month"] = table["date"].dt.strftime("%Y-%m")

st.caption("Обіг по місяцях, грн")
st.bar_chart(table.groupby("month")["sum"].sum())

with st.expander("Детальніше: усі рядки замовлень"):
    st.dataframe(
        table[["date", "order_id", "code", "name", "qty", "price", "sum"]],
        hide_index=True,
    )
