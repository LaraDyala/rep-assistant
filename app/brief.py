# app/brief.py – ЛОГІКА: рахує показники клієнта і складає бриф. Без print, open і st.
import pandas as pd
from app.config import INACTIVE_DAYS, SEASONAL_CATEGORIES


def filter_sales(sales, client_id, months, today):
    """Продажі одного клієнта за останні `months` місяців до дати `today`."""
    start = today - pd.DateOffset(months=months)
    mask = (sales["client_id"] == client_id) & (sales["date"] > start)
    return sales[mask]


def summarize(sales):
    """Повертає словник: turnover (обіг, грн), orders (кількість замовлень), avg_order (середнє замовлення).

    Порожня таблиця -> усі три значення 0.
    """
    if sales.empty:
        return {"turnover": 0, "orders": 0, "avg_order": 0}

    turnover = (sales["qty"] * sales["price"]).sum()
    orders = sales["order_id"].nunique()
    return {
        "turnover": round(turnover),
        "orders": orders,
        "avg_order": round(turnover / orders) if orders else 0,
    }


def days_since_last_order(sales, today):
    """Скільки днів минуло від останнього замовлення клієнта. Немає замовлень -> None."""
    if sales.empty:
        return None
    return (today - sales["date"]. max()).days


def sleeping_categories(sales, products, today, months=3, seasonal=()):
    """Категорії, які клієнт купував раніше, але НЕ купував останні `months` місяців.

    seasonal – категорії, які не вважаємо «сплячими» (сезонні товари).
    Повертає відсортований список назв категорій.
    """
    if sales.empty:
        return []

    with_cat = sales.merge(products[["code", "category"]], on="code", how="left")
    start = today - pd.DateOffset(months=months)

    before = set(with_cat[with_cat["date"] <= start]["category"])
    recent = set(with_cat[with_cat["date"] > start]["category"])

    sleeping = before - recent - set(seasonal)
    return sorted(sleeping)


def make_brief(overdue_days, sales, products, today):
    """Бриф перед візитом: до 3 коротких рядків, найважливіше – першим.

    overdue_days – на скільки днів прострочена оплата (0 – не прострочена)
    sales        – УСІ продажі одного клієнта
    """
    lines = []

    if overdue_days > 0:
        lines.append(f"⛔ Прострочена оплата {overdue_days} дн. – спершу оплата, потім нове замовлення")

    days = days_since_last_order(sales, today)
    if days is None:
        lines.append("🆕 Ще немає замовлень – познайомити з асортиментом")
    elif days > INACTIVE_DAYS:
        lines.append(f"⚠️ Останнє замовлення {days} дн. тому – клієнт згасає")

    sleeping = sleeping_categories(sales, products, today, seasonal=SEASONAL_CATEGORIES)
    if sleeping:
        lines.append(f"💤 Не купує 3+ міс.: {', '.join(sleeping)} – спитати чому")

    if not lines:
        lines.append("✅ Без тривожних змін")

    return lines[:3]
